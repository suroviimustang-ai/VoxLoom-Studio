"""Translate Russian event descriptions locally, before loading FlexSED."""

import gc
import re

from .i18n import tr
from .processing import model_directory

FILES = (
    "config.json",
    "pytorch_model.bin",
    "source.spm",
    "target.spm",
    "vocab.json",
    "tokenizer_config.json",
)

# Short audio descriptions are ambiguous to a general translator ("хлопок"
# can mean cotton). Reviewed sound terms take precedence over model output.
SOUND_TERMS = {
    "речь": "speech",
    "разговор": "conversation",
    "разговоры": "conversation",
    "голос": "human voice",
    "голоса": "human voices",
    "шепот": "whispering",
    "шептание": "whispering",
    "смех": "laughter",
    "кашель": "coughing",
    "чихание": "sneezing",
    "дыхание": "breathing",
    "храп": "snoring",
    "крик": "screaming",
    "крики": "screaming",
    "плач": "crying",
    "плач ребенка": "baby crying",
    "плач младенца": "baby crying",
    "лай": "dog barking",
    "лай собаки": "dog barking",
    "собачий лай": "dog barking",
    "собака": "dog",
    "кошка": "cat",
    "мяуканье": "cat meowing",
    "пение птиц": "birdsong",
    "птицы": "birds",
    "хлопок": "a bang",
    "хлопок двери": "door slamming",
    "хлопанье двери": "door slamming",
    "скрип двери": "door creaking",
    "стук в дверь": "knocking on a door",
    "шаги": "footsteps",
    "стук": "knocking",
    "щелчки": "clicking",
    "щелчок": "a click",
    "скрип": "creaking",
    "звон": "ringing",
    "разбитое стекло": "glass breaking",
    "звон стекла": "glass clinking",
    "шум воды": "water noise",
    "текущая вода": "running water",
    "дождь": "rain",
    "ветер": "wind",
    "гром": "thunder",
    "шум вентилятора": "fan noise",
    "гул": "humming noise",
    "музыка": "music",
    "пение": "singing",
    "аплодисменты": "applause",
    "звонок телефона": "telephone ringing",
    "телефон": "telephone ringing",
    "сирена": "siren",
    "двигатель": "engine",
    "шум двигателя": "engine noise",
    "клавиатура": "typing on a keyboard",
    "выстрел": "gunshot",
    "взрыв": "explosion",
    "тишина": "silence",
}


def available():
    directory = model_directory("query-ru-en")
    return all((directory / name).is_file() for name in FILES)


def translate_queries(queries: list[str]) -> list[str]:
    indices = [i for i, text in enumerate(queries) if re.search(r"[А-Яа-яЁё]", text)]
    if not indices:
        return list(queries)
    if not available():
        raise RuntimeError(
            tr(
                "Russian sound queries require OPUS-MT. Open Models → Download and install, import its offline pack, or enter descriptions in English."
            )
        )
    result = list(queries)
    remaining = []
    for index in indices:
        known = SOUND_TERMS.get(
            " ".join(queries[index].casefold().replace("ё", "е").split())
        )
        if known:
            result[index] = known
        else:
            remaining.append(index)
    indices = remaining
    if not indices:
        return result
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    torch.set_num_threads(2)
    directory = str(model_directory("query-ru-en"))
    tokenizer = MarianTokenizer.from_pretrained(directory, local_files_only=True)
    model = MarianMTModel.from_pretrained(directory, local_files_only=True).eval()
    try:
        with torch.inference_mode():
            tokens = tokenizer(
                [queries[i] for i in indices], padding=True, return_tensors="pt"
            )
            generated = model.generate(
                **tokens, max_new_tokens=96, num_beams=4, do_sample=False
            )
            translated = tokenizer.batch_decode(generated, skip_special_tokens=True)
        for index, text in zip(indices, translated, strict=True):
            text = text.strip().rstrip(".!?")
            if not text or re.search(r"[А-Яа-яЁё]", text) or len(text) > 240:
                raise RuntimeError(
                    tr(
                        "Could not translate this sound query: {v0}. Try a simpler description or English words.",
                        v0=queries[index],
                    )
                )
            result[index] = text
    finally:
        del model, tokenizer
        gc.collect()
    return result
