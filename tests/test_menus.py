import json
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from PyQt6 import QtCore as C
from PyQt6 import QtWidgets as W

from voxloom.ui_language import initialize
from voxloom.window import MainWindow


@pytest.fixture
def window(tmp_path, app):
    settings = C.QSettings(str(tmp_path / "settings.ini"), C.QSettings.Format.IniFormat)
    initialize(app, settings)
    widget = MainWindow(settings)
    widget.show()
    app.processEvents()
    yield widget
    widget.job = None
    widget.close()
    widget.deleteLater()
    settings.setValue("ui_language", "en")
    initialize(app, settings)
    app.sendPostedEvents(None, C.QEvent.Type.DeferredDelete)
    app.processEvents()


def test_menu_translation_preserves_clap_queries_and_labels(window):
    expected = ["&File", "&Edit", "&View", "&Process", "&About"]
    assert [a.text() for a in window.menuBar().actions()] == expected
    assert window.language.currentData() == "en"
    window.language.setCurrentIndex(window.language.findData("auto"))
    for code in ("ru", "en"):
        window.ui_language.setCurrentIndex(window.ui_language.findData(code))
        assert window.event_queries.text() == "Speech, Conversation, Whispering"
        assert window.language.currentData() == "auto"
        assert window.menus.actions[code].isChecked()
    assert [a.text() for a in window.menuBar().actions()] == expected


def test_vosk_switch_preserves_transcript_and_routes_request(window):
    window.tool_tabs.setCurrentIndex(2)
    window.source = np.zeros((32000, 1), np.float32)
    window.rate = 16000
    window.transcript.setPlainText("Existing transcript")
    window.asr_backend.setCurrentIndex(window.asr_backend.findData("vosk"))
    assert window.asr_model.isHidden() and window.language.isHidden()
    assert not window.vosk_model_button.isHidden()
    assert window.transcript.toPlainText() == "Existing transcript"
    window.vosk_model_path = "C:/models/example"
    window.select_range(0, 1)
    window.run_job = Mock()
    window.transcribe()
    request = window.run_job.call_args.args[0]
    assert request["backend"] == "vosk"
    assert request["model_path"] == "C:/models/example"
    window.asr_backend.setCurrentIndex(0)
    assert not window.language.isHidden() and window.vosk_model_button.isHidden()


def test_model_download_buttons_show_sources_and_route_without_audio(
    window, monkeypatch
):
    from voxloom import model_manager

    monkeypatch.setattr(model_manager, "ready", lambda *_: False)
    window.run_job = Mock()
    window.transcript.setPlainText("Keep my transcript")
    dialog = model_manager.create_model_manager(window)
    table = dialog.findChild(W.QTableWidget)
    assert table.rowCount() == len(model_manager.catalog())
    assert "huggingface.co/Systran" in dialog.findChild(W.QLabel, "modelSource").text()
    table.cellWidget(1, 3).click()
    request = window.run_job.call_args.args[0]
    assert request == {"action": "download_model", "model": "whisper-small"}
    progress = window.run_job.call_args.kwargs["on_progress"]
    progress({"phase": "downloading", "downloaded": 5, "total": 10})
    assert window.progress.value() == 500
    callback = window.run_job.call_args.args[2]
    callback({"ok": True}, None)
    assert window.asr_model.currentText() == "small"
    assert window.transcript.toPlainText() == "Keep my transcript"
    dialog.deleteLater()


def test_installed_vosk_selected_after_verification(window, monkeypatch):
    from voxloom import model_manager

    monkeypatch.setattr(model_manager, "ready", lambda *_: True)
    window.run_job = Mock()
    dialog = model_manager.create_model_manager(window)
    table = dialog.findChild(W.QTableWidget)
    row = list(model_manager.catalog()).index("vosk-en")
    table.cellWidget(row, 3).click()
    assert window.run_job.call_args.args[0] == {
        "action": "download_model",
        "model": "vosk-en",
    }
    window.run_job.call_args.args[2]({"ok": True, "already_installed": True}, None)
    assert window.asr_backend.currentData() == "vosk"
    assert window.vosk_model_path
    dialog.deleteLater()


def test_separate_transport_buttons_preserve_position(window):
    window.source = np.zeros((48000 * 3, 2), np.float32)
    window.rate = 48000
    player = SimpleNamespace(playing=True, stream=object(), position=36000)
    player.pause = Mock(side_effect=lambda: setattr(player, "playing", False))
    player.play = Mock(side_effect=lambda *args: setattr(player, "playing", True))
    window.player = player
    window.refresh()
    window.play_button.click()
    player.pause.assert_not_called()
    window.pause_button.click()
    assert window.timeline.cursor == 0.75
    window.play_button.click()
    assert player.play.call_args.args[2] == 36000
    window.tick()
    assert window.play_button.text() == "Play"
    assert window.pause_button.text() == "Pause"
    window.stop_button.click()
    assert window.timeline.cursor == 0


def test_hum_controls_tooltips_and_worker_request(window):
    window.method.setCurrentIndex(window.method.findData("dsp"))
    assert window.hum_controls.isVisible()
    assert not window.noise_button.isVisible()
    window.hum_frequency.setValue(60)
    window.hum_harmonics.setValue(3)
    window.low_cut.setValue(0)
    window.use_noise.setChecked(True)
    window.process_audio = Mock()
    window.clean()
    request = window.process_audio.call_args.args[0]
    assert (request["hum_frequency"], request["hum_harmonics"], request["low_cut"]) == (
        60,
        3,
        0,
    )
    for index in range(window.method.count()):
        assert window.method.itemData(index, C.Qt.ItemDataRole.ToolTipRole)
    window.ui_language.setCurrentIndex(window.ui_language.findData("ru"))
    assert "Подавляет" in window.method.itemData(3, C.Qt.ItemDataRole.ToolTipRole)
    assert "Подавляет" in window.method.toolTip()
    assert window.hum_frequency.value() == 60


def test_effect_chain_keeps_independent_option_snapshots(window):
    window.source = np.zeros((16000, 2), np.float32)
    window.method.setCurrentIndex(window.method.findData("speech_eq"))
    window.effect_options["speech_eq"] = {"body": -5}
    window.add_pipeline_stage("denoise")
    window.effect_options["speech_eq"]["body"] = 2
    assert window.pipeline_stages[0].request["effect_options"] == {"body": -5}
    assert window.effect_settings_button.isVisible()
    assert not window.hum_controls.isVisible()


def test_preview_uses_channel_cursor_and_does_not_commit(window, monkeypatch):
    from voxloom import effect_ui

    data = np.arange(16000 * 30, dtype=np.float32).reshape(-1, 2) / 1000000
    window.source = data.copy()
    window.rate = 16000
    window.reset_channels()
    window.channel.setCurrentIndex(window.channel.findData(2))
    window.player.position = 12345
    window.seek(2.0)
    window.run_job = Mock()
    window.preview_cleanup()
    args = window.run_job.call_args.args
    np.testing.assert_array_equal(args[3], data[32000:192000, 1:2])
    dialog = Mock()
    monkeypatch.setattr(effect_ui, "PreviewDialog", dialog)
    args[2]({}, args[3] * 0.5)
    assert window.result is None and window.previous is None
    np.testing.assert_array_equal(window.source, data)
    dialog.return_value.exec.assert_called_once()


def test_russian_query_review_cancel_does_not_search(window, monkeypatch):
    from voxloom import events, query_ui

    monkeypatch.setattr(events, "available", lambda: True)
    dialog = Mock()
    dialog.return_value.exec.return_value = W.QDialog.DialogCode.Rejected
    monkeypatch.setattr(query_ui, "QueryReview", dialog)
    window.source = np.zeros((16000, 1), np.float32)
    window.event_queries.setText("лай собаки, речь")
    window.run_job = Mock()
    window._run_event_search = Mock()
    window.detect_events()
    call = window.run_job.call_args
    assert call.args[0]["action"] == "translate_queries"
    call.args[2]({"model_queries": ["dog barking", "speech"]}, None)
    call.kwargs["on_finished"](True)
    window._run_event_search.assert_not_called()


def test_menu_commands_follow_busy_and_selection_states(window, monkeypatch):
    actions = window.menus.actions
    assert actions["open"].isEnabled()
    assert not actions["export"].isEnabled()
    assert not actions["transcribe"].isEnabled()
    dialog = Mock(return_value=("", ""))
    monkeypatch.setattr(W.QFileDialog, "getOpenFileName", dialog)
    actions["open"].trigger()
    dialog.assert_called_once()
    window.job = object()
    window.refresh()
    assert not actions["open"].isEnabled()
    assert not actions["models"].isEnabled()
    assert not actions["en"].isEnabled()
    assert actions["cancel"].isEnabled()
    actions["open"].trigger()
    dialog.assert_called_once()


def test_text_undo_is_separate_from_processing_and_about_shows_version(
    window, monkeypatch
):
    from voxloom import __version__

    window.transcript.setFocus()
    W.QApplication.processEvents()
    window.update_transport_shortcuts()
    assert not any(shortcut.isEnabled() for shortcut in window.transport_shortcuts)
    window.transcript.insertPlainText("Sample transcript")
    window.menus.refresh()
    assert window.menus.actions["undo"].isEnabled()
    window.menus.actions["undo"].trigger()
    assert not window.transcript.toPlainText()
    window.menus.refresh()
    window.menus.actions["redo"].trigger()
    assert window.transcript.toPlainText() == "Sample transcript"
    assert window.menus.actions["undo_processing"].shortcut().toString() == "Ctrl+Alt+Z"
    about = Mock()
    monkeypatch.setattr(W.QMessageBox, "about", about)
    window.menus.actions["about"].trigger()
    assert __version__ in about.call_args.args[2]


@pytest.mark.parametrize("outcome", ["success", "error", "cancel", "start_error"])
@pytest.mark.parametrize("action", ["transcribe", "download_model", "intelligibility"])
def test_read_only_jobs_keep_playback_and_transport_available(
    window, monkeypatch, outcome, action
):
    from voxloom.jobs import Job

    window.source = np.zeros((48000 * 3, 1), np.float32)
    window.selection = (0.5, 2.0)
    player = SimpleNamespace(playing=True, stream=None, position=24000)
    player.pause = Mock(side_effect=lambda: setattr(player, "playing", False))
    player.play = Mock(side_effect=lambda *args: setattr(player, "playing", True))
    window.player = player
    window.error = Mock()
    start = Mock(
        side_effect=OSError("worker could not start")
        if outcome == "start_error"
        else None
    )
    monkeypatch.setattr(Job, "start", start)
    if action == "transcribe":
        window.transcribe()
    else:
        window.run_job(
            {"action": action, "model": "whisper-small"}, "Download", lambda *_: None
        )
    player.pause.assert_not_called()
    assert player.playing
    assert window.play_button.isEnabled() and window.stop_button.isEnabled()
    if outcome == "start_error":
        assert window.job is None
        window.error.assert_called_once()
        return
    assert not window.a_b.isEnabled() and not window.open_button.isEnabled()
    assert start.call_args.args[0]["action"] == action
    window.toggle_play()
    assert not player.playing
    window.toggle_play()
    assert player.playing
    window.stop()
    assert not player.playing
    window.toggle_play()
    player.pause.reset_mock()
    job = window.job
    job.cancelled = outcome == "cancel"
    response = dict(
        ok=outcome == "success",
        text="Test",
        segments=[],
        language="en",
        error="Test error",
    )
    job.finished.emit(response, None)
    player.pause.assert_not_called()
    assert player.playing and window.job is None
    assert window.selection == (0.5, 2.0)


@pytest.mark.parametrize("action", ["load", "denoise", "normalize"])
def test_audio_replacement_jobs_still_pause_playback(window, monkeypatch, action):
    from voxloom.jobs import Job

    window.source = np.zeros((48000, 1), np.float32)
    player = SimpleNamespace(playing=True, stream=None)
    player.pause = Mock(side_effect=lambda: setattr(player, "playing", False))
    window.player = player
    monkeypatch.setattr(Job, "start", Mock())
    window.run_job({"action": action}, "Test", lambda *_: None)
    player.pause.assert_called_once()
    assert not window.play_button.isEnabled()
    window.toggle_play()
    assert not player.playing


@pytest.fixture
def stereo_window(window):
    window.source = np.column_stack(
        [np.linspace(-0.2, 0.2, 4800), np.linspace(0.01, -0.01, 4800)]
    ).astype(np.float32)
    window.source.setflags(write=False)
    window.reset_channels()
    window.timeline.set_audio(window.source, None, window.rate)
    window.refresh()
    return window


def test_channel_edits_preserve_other_samples_and_undo(stereo_window):
    window = stereo_window
    original = window.source.copy()

    def complete(request, title, callback, data, noise=None):
        callback({}, data.copy() * 0.5)

    window.run_job = complete
    window.channel.setCurrentIndex(1)
    window.select_range(0.02, 0.06)
    window.clean()
    first = window.result.copy()
    np.testing.assert_array_equal(first[:, 1], original[:, 1])
    np.testing.assert_array_equal(first[:960], original[:960])
    np.testing.assert_array_equal(first[2880:], original[2880:])
    assert np.max(abs(first[1200:2400, 0] - original[1200:2400, 0])) > 0
    window.channel.setCurrentIndex(2)
    window.select_range(0, 0)
    window.clean()
    np.testing.assert_array_equal(window.result[:, 0], first[:, 0])
    np.testing.assert_allclose(window.result[:, 1], original[:, 1] * 0.5)
    window.undo()
    np.testing.assert_array_equal(window.result, first)
    np.testing.assert_array_equal(window.source, original)


def test_intelligibility_routes_timeline_selection_and_reopens_excerpt(
    stereo_window, monkeypatch
):
    from voxloom import intelligibility_ui as ui

    window = stereo_window
    window.result = window.source * 0.5
    window.channel.setCurrentIndex(2)
    window.select_range(0.02, 0.08)
    window.run_job = Mock()
    monkeypatch.setattr(ui, "ready", lambda _: True)
    window.menus.actions["intelligibility"].trigger()
    call = window.run_job.call_args
    assert call.args[0]["action"] == "intelligibility"
    np.testing.assert_array_equal(call.args[3], window.source[960:3840, 1:2])
    np.testing.assert_array_equal(
        call.kwargs["comparison"], window.result[960:3840, 1:2]
    )

    def review(dialog):
        table = dialog.findChild(W.QTableWidget)
        assert table.item(1, 0).text() == "2"
        assert table.item(1, 4).text() == "+0.100"
        table.selectRow(1)
        select = next(
            b
            for b in dialog.findChildren(W.QPushButton)
            if b.text() == "Select excerpt"
        )
        assert select.isEnabled()
        select.click()

    monkeypatch.setattr(W.QDialog, "exec", review)
    report = {
        "channels": [
            {
                "medians": [0.6, 0.7],
                "excerpts": [{"start": 0.01, "end": 0.04, "scores": [0.6, 0.7]}],
            }
        ]
    }
    call.args[2](report, None)
    assert window.selection == pytest.approx((0.03, 0.06))


def test_missing_intelligibility_model_opens_correct_download(
    stereo_window, monkeypatch
):
    from voxloom import intelligibility_ui as ui
    from voxloom.model_manager import create_model_manager

    monkeypatch.setattr(ui, "ready", lambda _: False)
    manager = Mock()
    monkeypatch.setattr(ui, "show_model_manager", manager)
    stereo_window.menus.actions["intelligibility"].trigger()
    manager.assert_called_once_with(stereo_window, "squim-objective")
    dialog = create_model_manager(stereo_window, "squim-objective")
    table = dialog.findChild(W.QTableWidget)
    assert table.item(table.currentRow(), 0).text() == "SQUIM Objective"
    dialog.deleteLater()


def test_selected_channel_reaches_audio_jobs_and_noise_profile(stereo_window):
    window = stereo_window
    window.noise = window.source[:1000].copy()
    window.use_noise.setChecked(True)
    window.run_job = Mock()
    window.channel.setCurrentIndex(2)
    window.clean()
    args = window.run_job.call_args.args
    np.testing.assert_array_equal(args[3], window.source[:, 1:2])
    np.testing.assert_array_equal(args[4], window.noise[:, 1:2])
    window.detect()
    np.testing.assert_array_equal(
        window.run_job.call_args.args[3], window.source[:, 1:2]
    )
    window.select_range(0.02, 0.06)
    window.transcribe()
    np.testing.assert_array_equal(
        window.run_job.call_args.args[3], window.source[960:2880, 1:2]
    )


def test_channel_switch_keeps_transcripts_and_playback_position(stereo_window):
    window = stereo_window
    window.channel.setCurrentIndex(1)
    window.select_range(0.02, 0.06)
    window.transcript.setPlainText("Left transcript")
    player = SimpleNamespace(playing=True, stream=object(), position=1440)
    player.pause = Mock(side_effect=lambda: setattr(player, "playing", False))
    player.play = Mock(side_effect=lambda *args: setattr(player, "playing", True))
    window.player = player
    window.channel.setCurrentIndex(2)
    np.testing.assert_array_equal(player.play.call_args.args[0], window.source[:, 1:2])
    assert player.play.call_args.args[2] == 1440
    assert window.transcript.toPlainText() == ""
    window.transcript.setPlainText("Right transcript")
    window.channel.setCurrentIndex(1)
    assert window.transcript.toPlainText() == "Left transcript"
    window.channel.setCurrentIndex(2)
    assert window.transcript.toPlainText() == "Right transcript"


def test_export_keeps_stereo_and_channel_is_locked_during_jobs(
    stereo_window, monkeypatch, tmp_path
):
    window = stereo_window
    window.path = str(tmp_path / "original.wav")
    window.channel.setCurrentIndex(2)
    window.run_job = Mock()
    monkeypatch.setattr(
        W.QFileDialog,
        "getSaveFileName",
        lambda *args: (str(tmp_path / "result.wav"), ""),
    )
    window.export_audio()
    np.testing.assert_array_equal(window.run_job.call_args.args[3], window.source)
    window.job = SimpleNamespace(action="transcribe")
    window.refresh()
    assert not window.channel.isEnabled()
    assert window.play_button.isEnabled()


def test_channel_labels_translate_and_loading_resets_selection(stereo_window):
    window = stereo_window
    assert [window.channel.itemText(i) for i in range(3)] == [
        "All channels",
        "Left · L",
        "Right · R",
    ]
    window.channel.setCurrentIndex(2)
    window.ui_language.setCurrentIndex(window.ui_language.findData("ru"))
    assert window.channel.currentText() == "Правый · R"
    assert window._channel == window.timeline.channel == 2
    window.source = np.zeros((200, 1), np.float32)
    window.reset_channels()
    assert window.channel.count() == 2
    assert window._channel == window.timeline.channel == 0
    assert not window._channel_sessions


def test_empty_channel_allows_selection_asr_after_batch_mode(stereo_window):
    from voxloom.speech import Region

    window = stereo_window
    window.regions = [Region(0.01, 0.04)]
    window.update_regions()
    window.transcribe_all.setChecked(True)
    window.channel.setCurrentIndex(1)
    window.select_range(0.01, 0.03)
    assert not window.transcribe_all.isChecked()
    assert window.transcribe_button.isEnabled()
    window.run_job = Mock()
    window.transcribe()
    assert "regions" not in window.run_job.call_args.args[0]


def test_region_edit_survives_navigation_language_and_json_export(stereo_window):
    from voxloom.speech import Region

    window = stereo_window
    window.regions = [Region(0.01, 0.04, "first"), Region(0.05, 0.08, "second")]
    window.update_regions()
    window.select_region(0)
    window.run_job = Mock()
    window.transcribe()
    window.run_job.call_args.args[2](
        {
            "text": "first",
            "language": "en",
            "segments": [{"start": 0, "end": 0.03, "text": "first"}],
        },
        None,
    )
    window.transcript.selectAll()
    window.transcript.insertPlainText("Исправленный текст")
    window.ui_language.setCurrentIndex(window.ui_language.findData("ru"))
    window.select_region(1)
    assert window.transcript.toPlainText() == "second"
    window.select_region(0)
    assert window.transcript.toPlainText() == "Исправленный текст"
    assert window.save_srt_button.isEnabled()
    assert window.transcript_segments == [{"start": 0.01, "end": 0.04, "text": "first"}]
    window.write_text = Mock()
    window.export_regions()
    assert (
        json.loads(window.write_text.call_args.args[2])["regions"][0]["text"]
        == "Исправленный текст"
    )


def test_parameter_help_translates_without_changing_settings(window):
    controls = [
        window.strength,
        window.hum_frequency,
        window.hum_harmonics,
        window.low_cut,
        window.use_noise,
        window.noise_button,
        window.threshold,
        window.silence,
        window.asr_model,
        window.language,
        window.event_queries,
        window.event_threshold,
        window.event_channel,
        window.norm_mode,
        window.target,
    ]
    before = [widget.toolTip() for widget in controls]
    assert all(before)
    window.threshold.setValue(0.35)
    window.silence.setValue(700)
    window.ui_language.setCurrentIndex(window.ui_language.findData("ru"))
    assert all(
        widget.toolTip() != english
        for widget, english in zip(controls, before, strict=True)
    )
    assert window.threshold.value() == 0.35 and window.silence.value() == 700
    assert "Меньше" in window.threshold.toolTip()
    assert window.auto_height.text() == "Автомасштабирование"
    assert window.hum_frequency.suffix() == window.low_cut.suffix() == " Гц"
    assert window.listen_button.text() == "Прослушать"
    assert window.strength_label.toolTip() == window.strength.toolTip()
    for form in window.findChildren(W.QFormLayout):
        for control in (
            window.hum_frequency,
            window.hum_harmonics,
            window.low_cut,
            window.threshold,
            window.silence,
        ):
            caption = form.labelForField(control)
            if caption is not None:
                assert caption.toolTip() == control.toolTip()


def test_target_help_tracks_normalization_mode_and_language(window):
    assert "LUFS" in window.target.toolTip()
    window.norm_mode.setCurrentIndex(window.norm_mode.findData("peak"))
    assert "dBFS" in window.target.toolTip() and "LUFS" not in window.target.toolTip()
    window.ui_language.setCurrentIndex(window.ui_language.findData("ru"))
    assert "громче" in window.target.toolTip()
    window.norm_mode.setCurrentIndex(window.norm_mode.findData("lufs"))
    assert "LUFS" in window.target.toolTip() and "0,4" in window.target.toolTip()


@pytest.mark.parametrize("cancel", [False, True])
def test_batch_ui_streams_preserves_text_and_does_not_pause(
    stereo_window, monkeypatch, cancel
):
    from voxloom.jobs import Job
    from voxloom.speech import Region

    window = stereo_window
    window.channel.setCurrentIndex(2)
    window.regions = [Region(0.01, 0.03), Region(0.05, 0.09)]
    window.update_regions()
    window.select_range(0, 0)
    window.transcript.setPlainText("Previously edited text")
    window.transcribe_all.setChecked(True)
    assert window.transcribe_button.isEnabled()
    assert "2" in window.transcribe_button.text()
    monkeypatch.setattr(Job, "start", Mock())
    window.player.pause = Mock()
    window.transcribe()
    window.player.pause.assert_not_called()
    request, data, noise = Job.start.call_args.args
    assert request["regions"] == [r.as_dict() for r in window.regions]
    np.testing.assert_array_equal(data, window.source[:, 1:2])
    assert window.transcript.isReadOnly()
    job = window.job
    record = dict(
        index=0,
        start=0.01,
        end=0.03,
        completed=1,
        total=2,
        ok=True,
        text="<b>literal words</b>",
        segments=[dict(start=0.01, end=0.03, text="words")],
    )
    job.progress.emit(record)
    assert window.transcript.toPlainText().startswith("Previously edited text")
    assert "<b>literal words</b>" in window.transcript.toPlainText()
    assert window.progress.value() == 1
    assert window.regions[0].text == record["text"]
    if cancel:
        job.cancelled = True
        job.finished.emit(dict(ok=False, error="Cancelled"), None)
    else:
        job.finished.emit(dict(ok=True, regions=[record], errors=0), None)
    assert window.transcript.toPlainText().count(record["text"]) == 1
    assert window.transcript_segments[0]["start"] == 0.01
    assert not window.transcript.isReadOnly()
    window.select_region(0)
    assert "Previously edited text" in window.transcript.toPlainText()


def test_job_drains_completed_progress_before_cleanup_on_cancel(window):
    import json
    import tempfile
    from pathlib import Path

    from voxloom.jobs import Job

    job = Job(window)
    job.temp = tempfile.TemporaryDirectory()
    job.batch_transcription = True
    progress = Path(job.temp.name) / "progress"
    progress.mkdir()
    (progress / "000001.json").write_text(json.dumps(dict(completed=1, text="first")))
    events = []
    job.progress.connect(lambda r: events.append(r["text"]))
    job.finished.connect(lambda *_: events.append("finished"))
    job._settle(dict(ok=False, error="Cancelled"), None)
    assert events == ["first", "finished"]
    assert not progress.exists()


@pytest.mark.parametrize("outcome", ["success", "cancel", "failure"])
def test_pipeline_uses_previous_result_and_preserves_undo(
    stereo_window, monkeypatch, outcome
):
    from voxloom.jobs import Job
    from voxloom.pipeline import Stage

    window = stereo_window
    window.channel.setCurrentIndex(1)
    window.pipeline_stages = [
        Stage(
            dict(
                action="denoise",
                method="dsp",
                strength=0.5,
                hum_frequency=50,
                hum_harmonics=6,
                low_cut=70,
            )
        ),
        Stage(dict(action="normalize", mode="peak", target=-3)),
        Stage(dict(action="denoise", method="rnnoise", strength=0.8), enabled=False),
    ]
    start = Mock()
    monkeypatch.setattr(Job, "start", start)
    window.error = Mock()
    source = window.source.copy()
    window.run_pipeline()
    assert start.call_count == 1
    first = window.job
    first.finished.emit(dict(ok=True), source[:, :1] * 0.5)
    assert start.call_count == 2
    np.testing.assert_array_equal(start.call_args.args[1], source[:, :1] * 0.5)
    assert window.previous is None
    second = window.job
    if outcome == "success":
        second.finished.emit(dict(ok=True), source[:, :1] * 0.25)
        np.testing.assert_array_equal(window.result[:, :1], source[:, :1] * 0.25)
    else:
        second.cancelled = outcome == "cancel"
        second.finished.emit(dict(ok=False, error="Interrupted"), None)
        np.testing.assert_array_equal(window.result[:, :1], source[:, :1] * 0.5)
    assert start.call_count == 2 and window._pipeline_run is None
    np.testing.assert_array_equal(window.result[:, 1], source[:, 1])
    window.undo()
    assert window.result is None
    np.testing.assert_array_equal(window.source, source)


def test_pipeline_stage_is_a_snapshot_and_dialog_can_reorder(stereo_window):
    from voxloom.pipeline import PipelineDialog

    window = stereo_window
    window.noise = window.source.copy()
    window.use_noise.setChecked(True)
    window.add_pipeline_stage("denoise")
    window.strength.setValue(10)
    window.noise[:] = 0
    assert window.pipeline_stages[0].request["strength"] == 0.8
    assert np.max(abs(window.pipeline_stages[0].noise)) > 0
    window.add_pipeline_stage("normalize")
    dialog = PipelineDialog(window)
    dialog.list.setCurrentRow(1)
    dialog.move(-1)
    assert window.pipeline_stages[0].request["action"] == "normalize"
    dialog.list.item(0).setCheckState(C.Qt.CheckState.Unchecked)
    assert not window.pipeline_stages[0].enabled
    dialog.list.setCurrentRow(1)
    dialog.remove()
    assert not dialog.run_button.isEnabled()
    dialog.close()


def test_chain_editor_uses_stage_units_not_current_mode(stereo_window):
    from voxloom.pipeline import PipelineDialog, Stage

    window = stereo_window
    window.pipeline_stages = [Stage(dict(action="normalize", mode="peak", target=-3))]
    window.norm_mode.setCurrentIndex(window.norm_mode.findData("lufs"))
    dialog = PipelineDialog(window)
    observed = []

    def change():
        editor = W.QApplication.activeModalWidget()
        control = editor.findChild(W.QDoubleSpinBox)
        observed.append((control.suffix(), control.toolTip()))
        control.setValue(-8)
        editor.accept()

    C.QTimer.singleShot(0, change)
    dialog.edit()
    assert observed[0][0] == " dBFS" and "dBFS" in observed[0][1]
    assert window.pipeline_stages[0].request["target"] == -8
    dialog.close()


def test_chain_editor_adds_single_steps_presets_and_bypass(stereo_window):
    from PyQt6.QtTest import QTest

    from voxloom.pipeline import PipelineDialog

    window = stereo_window
    dialog = PipelineDialog(window)
    dialog.show()

    def click(button):
        QTest.mouseClick(button, C.Qt.MouseButton.LeftButton)

    assert not dialog.run_button.isEnabled() and dialog.hint.text()
    dialog.filter.setCurrentIndex(dialog.filter.findData("peak"))
    click(dialog.add_button)
    assert window.pipeline_stages[0].request == dict(
        action="normalize", mode="peak", target=-1
    )
    click(dialog.preset_button)
    assert dialog.list.count() == 4 and dialog.list.currentRow() == 1
    click(dialog.buttons[0])
    assert window.pipeline_stages[0].request["method"] == "spectral"
    dialog.list.item(0).setCheckState(C.Qt.CheckState.Unchecked)
    assert not window.pipeline_stages[0].enabled
    click(dialog.buttons[3])
    assert dialog.list.count() == 3 and dialog.run_button.isEnabled()
    window.result = window.source.copy()
    window.a_b.setCurrentIndex(1)
    second = PipelineDialog(window)
    assert (
        second.input_track.currentData() == "original"
        and second.input_track.model().item(1).isEnabled()
    )
    second.close()
    dialog.close()


def test_chain_checks_model_before_processing(stereo_window, monkeypatch):
    from voxloom import processing
    from voxloom.pipeline import PipelineDialog

    monkeypatch.setattr(processing, "whisper_ready", lambda _: False)
    window = stereo_window
    dialog = PipelineDialog(window)
    dialog.outcome.setCurrentIndex(dialog.outcome.findData("text"))
    assert not dialog.run_button.isEnabled() and "Models" in dialog.hint.text()
    dialog.add_filter()
    window.error = Mock()
    window.run_job = Mock()
    window.run_pipeline("text", "original")
    window.error.assert_called_once()
    window.run_job.assert_not_called()
    dialog.recognizer.setCurrentIndex(dialog.recognizer.findData("vosk"))
    window.vosk_model_path = ""
    dialog.refresh_buttons()
    assert not dialog.run_button.isEnabled() and "folder" in dialog.hint.text()
    dialog.outcome.setCurrentIndex(dialog.outcome.findData("speech"))
    assert dialog.run_button.isEnabled()
    dialog.close()


def test_missing_filter_model_is_named_and_can_be_bypassed(stereo_window, monkeypatch):
    from voxloom import model_downloads, model_manager
    from voxloom.pipeline import PipelineDialog

    window = stereo_window
    monkeypatch.setattr(model_downloads, "ready", lambda key: False)
    window.add_pipeline_stage("denoise", "deepfilter")
    window.add_pipeline_stage("normalize", "peak")
    dialog = PipelineDialog(window)
    assert not dialog.run_button.isEnabled() and "DeepFilterNet3" in dialog.hint.text()
    dialog.list.item(0).setCheckState(C.Qt.CheckState.Unchecked)
    assert dialog.run_button.isEnabled()
    dialog.list.item(0).setCheckState(C.Qt.CheckState.Checked)
    show = Mock()
    monkeypatch.setattr(model_manager, "show_model_manager", show)
    dialog.models_button.click()
    show.assert_called_once_with(window, "DeepFilterNet3")
    assert len(window.pipeline_stages) == 2
    dialog.close()


def test_chain_cap_and_repeated_filter_settings_are_independent(
    stereo_window, monkeypatch
):
    from voxloom.pipeline import PipelineDialog

    window = stereo_window
    dialog = PipelineDialog(window)
    dialog.add_filter()
    window.strength.setValue(20)
    dialog.add_filter()
    assert [s.request["strength"] for s in window.pipeline_stages] == [0.8, 0.2]
    for _ in range(10):
        dialog.add_preset()
    assert dialog.list.count() == 32
    window.error = Mock()
    warn = Mock()
    monkeypatch.setattr(W.QMessageBox, "warning", warn)
    dialog.add_preset()
    warn.assert_called_once()
    dialog.add_filter()
    window.error.assert_called_once()
    assert dialog.list.count() == len(window.pipeline_stages) == 32
    dialog.close()


def test_repeat_runs_start_from_original_unless_result_chosen(
    stereo_window, monkeypatch
):
    from voxloom.jobs import Job

    window = stereo_window
    window.add_pipeline_stage("denoise", "spectral")
    start = Mock()
    monkeypatch.setattr(Job, "start", start)
    for track, fraction in [("original", 1.0), ("original", 1.0), ("result", 0.5)]:
        window.run_pipeline("audio", track)
        data = start.call_args.args[1]
        np.testing.assert_array_equal(data, window.source * fraction)
        window.job.finished.emit(dict(ok=True), data.copy() * 0.5)
        np.testing.assert_array_equal(window.result, window.source * (fraction / 2))


def test_chain_transcribes_clean_selection_and_retains_other_edits(
    stereo_window, monkeypatch
):
    from voxloom import processing
    from voxloom.jobs import Job
    from voxloom.speech import Region

    window = stereo_window
    monkeypatch.setattr(processing, "whisper_ready", lambda _: True)
    start = Mock()
    monkeypatch.setattr(Job, "start", start)
    original = window.source.copy()
    previous = window.source.copy() * 0.3
    window.result = previous
    window.channel.setCurrentIndex(2)
    window.select_range(0.02, 0.08)
    outside = Region(0.09, 0.1, "outside")
    window.regions = [
        Region(0.01, 0.025, "old annotation"),
        Region(0.04, 0.05),
        outside,
    ]
    window.add_pipeline_stage("normalize", "peak")
    window.run_pipeline("text", "original")
    assert start.call_args.args[0]["action"] == "normalize"
    np.testing.assert_array_equal(start.call_args.args[1], original[960:3840, 1:2])
    window.job.finished.emit(dict(ok=True), original[960:3840, 1:2].copy() * 0.5)
    assert start.call_args.args[0]["action"] == "detect"
    np.testing.assert_array_equal(start.call_args.args[1], window.result[960:3840, 1:2])
    window.job.finished.emit(dict(ok=True, regions=[dict(start=0.01, end=0.035)]), None)
    request, audio = start.call_args.args[:2]
    assert request["action"] == "transcribe" and len(request["regions"]) == 1
    assert request["regions"][0]["start"] == pytest.approx(0.03)
    assert request["regions"][0]["end"] == pytest.approx(0.055)
    np.testing.assert_array_equal(audio, window.result[:, 1:2])
    assert window.regions[-1] is outside and (
        window.regions[0].start,
        window.regions[0].end,
    ) == (0.01, 0.02)
    assert "old annotation" in window.transcript.toPlainText()
    segment = dict(start=0.03, end=0.055, text="speech")
    record = dict(index=0, **segment, ok=True, segments=[segment], completed=1, total=1)
    window.job.progress.emit(record)
    window.job.finished.emit(dict(ok=True, regions=[record], errors=0), None)
    assert window.transcript.toPlainText().count("speech") == 1
    assert (
        window.transcript_segments == [segment] and window.regions[1].text == "speech"
    )
    assert window.selection == (0.02, 0.08) and window.transcribe_all.isChecked()
    np.testing.assert_array_equal(window.result[:, 0], previous[:, 0])
    np.testing.assert_array_equal(window.result[:960], previous[:960])
    np.testing.assert_array_equal(window.source, original)
    window.undo()
    np.testing.assert_array_equal(window.result, previous)


@pytest.mark.parametrize("outcome", ["silence", "cancel", "error"])
def test_chain_skips_asr_when_detection_cannot_return_speech(
    stereo_window, monkeypatch, outcome
):
    from voxloom import processing
    from voxloom.jobs import Job
    from voxloom.speech import Region

    window = stereo_window
    monkeypatch.setattr(processing, "whisper_ready", lambda _: True)
    start = Mock()
    monkeypatch.setattr(Job, "start", start)
    window.error = Mock()
    window.regions = [Region(0.01, 0.02)]
    window.transcript.setPlainText("keep this transcript")
    window.run_pipeline("text")
    assert start.call_args.args[0]["action"] == "detect"
    if outcome == "silence":
        window.job.finished.emit(dict(ok=True, regions=[]), None)
        assert not window.regions and "No speech" in window.message.text()
    else:
        window.job.cancelled = outcome == "cancel"
        window.job.finished.emit(dict(ok=False, error="Interrupted"), None)
        assert len(window.regions) == 1
    assert window.job is None and start.call_count == 1
    assert window.transcript.toPlainText() == "keep this transcript"
