# Strong-noise experiment: Whisper and Vosk

Measured 2026-11-30 (Whisper); Vosk added 2026-12-03. One public English clip, ten variants, all returned text. This is a deliberately severe example, not a general benchmark.

![VoxLoom 0.6.0 with Vosk and detected speech](../assets/benchmarks/strong-noise/images/vosk-cleanup.png)

The screenshot shows the real application after DeepFilterNet3 processing, actual VAD markers and unedited Vosk output. It illustrates operation, not accurate recognition: the stress test still has many errors.

[Listening report](../assets/benchmarks/strong-noise/comparison.html) · [Whisper data](../assets/benchmarks/strong-noise/whisper-results.json) · [Vosk data](../assets/benchmarks/strong-noise/vosk-results.json). GitHub shows HTML source; download the repository ZIP and open `assets/benchmarks/strong-noise/comparison.html` locally for the players. Individual WAV links are in the table.

## Word error rate

Lower is better. WER = (substitutions + deletions + insertions) / 68 reference words. Same source, noise draw, time span and ASR settings for every filter. The waveform and spectral plots use fixed scales; the app screenshots use display-only Auto scale.

| Input / filter | Listen / download | Whisper Small | Large-v3-Turbo | Vosk Small EN |
| --- | --- | ---: | ---: | ---: |
| Original reference | [WAV](../assets/benchmarks/strong-noise/audio/00-clean.wav) | 13.24% | 7.35% | 26.47% |
| Strong noise (-5 dB SNR) | [WAV](../assets/benchmarks/strong-noise/audio/01-noisy.wav) | 91.18% | 70.59% | 98.53% |
| Harmonic notch + high-pass | [WAV](../assets/benchmarks/strong-noise/audio/02-notch.wav) | 94.12% | 72.06% | 98.53% |
| Speech EQ | [WAV](../assets/benchmarks/strong-noise/audio/03-speech-eq.wav) | 86.76% | 72.06% | 95.59% |
| SpectralGate adaptive 95% | [WAV](../assets/benchmarks/strong-noise/audio/04-spectral-adaptive.wav) | 79.41% | 66.18% | 89.71% |
| SpectralGate noise profile 95% | [WAV](../assets/benchmarks/strong-noise/audio/05-spectral-profile.wav) | 85.29% | 72.06% | 86.76% |
| RNNoise 100% | [WAV](../assets/benchmarks/strong-noise/audio/06-rnnoise.wav) | 91.18% | 89.71% | 85.29% |
| DeepFilterNet3 80% | [WAV](../assets/benchmarks/strong-noise/audio/07-deepfilter-80.wav) | 88.24% | 76.47% | 86.76% |
| DeepFilterNet3 100% | [WAV](../assets/benchmarks/strong-noise/audio/08-deepfilter-100.wav) | 82.35% | 75.00% | 91.18% |
| Notch -> DeepFilterNet3 100% | [WAV](../assets/benchmarks/strong-noise/audio/09-chain.wav) | 86.76% | 67.65% | 92.65% |

![All measured error rates](../assets/benchmarks/strong-noise/images/whisper-comparison.png)

Whisper Large-v3-Turbo with adaptive SpectralGate had the lowest WER on the noisy variants (66.18%). That is still unreliable transcription. RNNoise substantially attenuated pauses but did not improve Small WER. Compact Vosk did not outperform Whisper here; these results say nothing about larger Vosk models or other recordings. No human intelligibility or MOS study was performed.

## Speech intelligibility estimates

On 2026-12-10, the VoxLoom assessment worker compared the noisy WAV above with
two filtered versions. Silero found speech on the noisy track. Both runs scored
the same six mono excerpts (14.71 s total) with SQUIM Objective. The model used
only the waveform being scored. The clean recording and transcript were used
in neither prediction.

| Recording | Median predicted STOI | Change from noisy | Whisper Small WER |
| --- | ---: | ---: | ---: |
| Strong noise | 0.555 | — | 91.18% |
| SpectralGate adaptive 95% | 0.677 | +0.122 | 79.41% |
| DeepFilterNet3 80% | 0.732 | +0.177 | 88.24% |

DeepFilterNet3 had the higher predicted intelligibility on this clip. Whisper
Small made fewer word errors after SpectralGate. To listen to the same passage
in all three WAVs, try 14.716–17.104 s. The scores there were 0.552, 0.685 and
0.734 respectively. [Assessment method](MODULES.md#speech-intelligibility)

## Source, licence and exact method

LibriSpeech dev-clean, utterance **1272-128104-0004**, 29.4 s, 16 kHz mono. Vassil Panayotov with the assistance of Daniel Povey; source LibriVox audiobooks. [OpenSLR source and licence](https://www.openslr.org/12), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Pinned mirror](https://huggingface.co/datasets/hf-internal-testing/librispeech_asr_dummy/tree/5be91486e11a2d616f4ec5db8d3fd248585ac07a), clean/validation row 4. Original SHA256: `07244790e9a8300bfcbf12c28ac5230792e75238d03b2ac167a72bf3943c5404`.

All published WAV files are labelled derivatives: one second padding at both ends and common gain 0.867927; noise and processing as indicated. Original source data is unchanged locally. The PCM16 listening copies differ from the inference float32 tracks only by quantization (less than one PCM16 step).

- Seed **20261130**. White noise / approximate pink noise / 60, 120, 180 Hz hum with component power weights 0.60 / 0.25 / 0.15 before summation. Scale the complete sum to **−5 dB** SNR against original-clip power, including natural pauses; this is not active-speech SNR.
- Every standalone filter starts from the same noisy copy. Notch: 60 Hz, three harmonics, Q=30, 70 Hz high-pass. Speech EQ: 320 Hz −3 dB, 3 kHz +3 dB (8 kHz band skipped at 16 kHz). SpectralGate 95%, adaptive or stationary with a 0.10–0.90 s noise-only profile. RNNoise 100%; DeepFilterNet3 at 80% and 100%; chain = notch followed by DeepFilterNet3 100%. No per-file normalization or hidden processing stage.
- Whisper: local CPU int8, English, beam 5, temperature 0, VAD on, condition_on_previous_text=False. Vosk: runtime 0.3.45, 16 kHz PCM16, own endpointing, no external VAD cut and no reference prompts. Input spans match.
- WER lowercases, normalizes Mr/Mr. to mister, retains internal apostrophes, splits hyphenated words and ignores punctuation. Proper names are not corrected. Original unpadded-demo scores differ because this experiment pads and uniformly scales the inputs.
- Vosk weights came from the [community mirror](https://huggingface.co/Migueldrm/vosk-model-small-en-us-0.15/tree/5d7ac4d8c5fe12d637d0bba3358ba808b7f6fe6a) after the publisher server failed from the test network. [File hashes and provenance](../assets/benchmarks/strong-noise/vosk-model-source.json) match that pinned mirror; publisher equivalence was not independently verified. Model weights are not in Git.

Reproduce the ten noisy-input variants and Whisper runs with `python tools/run_strong_noise_demo.py /path/to/1272-128104-0004.flac` from an installed source environment with Whisper and DeepFilterNet3 models. The input SHA256 is checked. The reference transcript and full options are in the JSON. Results are written into `artifacts/strong-noise-reproduction/`.

## Full uncorrected recognition output

Reference:

> LINNELL'S PICTURES ARE A SORT OF UP GUARDS AND AT EM PAINTINGS AND MASON'S EXQUISITE IDYLLS ARE AS NATIONAL AS A JINGO POEM MISTER BIRKET FOSTER'S LANDSCAPES SMILE AT ONE MUCH IN THE SAME WAY THAT MISTER CARKER USED TO FLASH HIS TEETH AND MISTER JOHN COLLIER GIVES HIS SITTER A CHEERFUL SLAP ON THE BACK BEFORE HE SAYS LIKE A SHAMPOOER IN A TURKISH BATH NEXT MAN

### Original reference

**Whisper Small**

Linnell's pictures are a sort of up-guards-and-adam paintings, and Mason's exquisite idylls are as national as a jingle poem. Mr. Birkitt Foster's landscapes smile at one much in the same way that Mr. Karker used to flash his teeth. And Mr. John Collier gives his sitter a cheerful slap in the back, before he says, like a a shampoo and a Turkish bath. Next man.

**Whisper Large-v3-Turbo**

linnell's pictures are a sort of up guards and adam paintings and mason's exquisite idles are as national as a jingo poem mr burkitt foster's landscapes smile at one much in the same way that mr carker used to flash his teeth and mr john collier gives his sitter a cheerful slap on the back before he says like a shampooer in a turkish bath next man You

**Vosk Small English 0.15**

the nils pictures are sort of up guards and adam paintings and masons exquisite it'll of or national as a jingle poem mr burke and fosters landscapes smile at one much in the same way that mr kercher used to flashes teeth and mr john collier gives a sitter a cheerful slap on the back before he says like a shampoo in a turkish bath next man

### Strong noise (-5 dB SNR)

**Whisper Small**

Who knows, but those cars are sort of up-guards and adamant, in fact. And this is as bizarre as it is as the national and the Indian War. Just a bit across this landscape, this narrow and much-need-seeing middle, I think, is the fastest speed. And if you turn the collar up, this is sort of a cheap little snack in the back before he says, I don't think he's really bad. That's man!

**Whisper Large-v3-Turbo**

Who knows, in case, are a sort of up-guard-and-advent, and uses this wizard, it is as natural as an angelic poet. Mr. Biff Foster's landscape is a smile-up, and is much-need-some in the middle of the country, and he could drive his teeth. And Mr. John Collier uses sort of a cheerful slap in the back, and told he says, about some of the weird things, that Thanks, man.

**Vosk Small English 0.15**

those visit the monkeys let's move

### Harmonic notch + high-pass

**Whisper Small**

Who knows, but those cars are sort of up-guard and adamant in those. And this is exclusive, it is as international as it can be, I would call it. Just a bit across these landscapes is an hour, and much less in the middle of the country, than across the street. And if you're doing a follow-up, this is sort of a cute little start in the back, before he says about coming here and not coming back. That's man.

**Whisper Large-v3-Turbo**

Who knows, in case, are a sort of up-guard-and-atomist, and using its exquisite readers as a national-evidential poet. Mr. Dick Foster's landscape has a smile-up, and much easier in the middle of the country who could cross his teeth. And Mr. John Hollyo, he's just sitting at two full staff in the back. Before he says, I'm going to come here in a full staff. The next man!

**Vosk Small English 0.15**

rules user the let's move

### Speech EQ

**Whisper Small**

Who knows, but those cars are sort of up-guards and adamant, in fact. And this is exclusive, those cars are national and European cars. Just a bit across these lanes, there's an hour and much in the middle of the traffic. It's the fastest speed. And if you turn the car off, this is sort of a cheap little snack in the back. Before he says, I don't think he's really bad. Thanks man!

**Whisper Large-v3-Turbo**

Who knows, in case, are a sort of up-guard-and-atomy, and he uses this wizard, it is as natural as an angelic poet. Mr. Biff Foster's landscape is a smiley, and is much easier to look at what he could find his teeth. And Mr. John Collier uses sort of a cheerful slap in the back, and told he says, I'm like, I'm confused, and I think it's bad. And rich man.

**Vosk Small English 0.15**

those user the in the city next move

### SpectralGate adaptive 95%

**Whisper Small**

who knows, because her sort of up guards and adamant conduct in this is exclusive to this era's national and European world, with the good posture, landscape, and style, and much needs to be made up of the content of each of the class's features. In Mr. John Carlyer, this is sort of a two-person slap in the back, before he says about That's what the TV is about. Next man!

**Whisper Large-v3-Turbo**

Who knows, which is, are a sort of up-guard-and-atom, and this is exquisite, either with Kara's national and Indian folklore, Mr. Griff Foster's landscape, a smiley and much-needed makeup of the country, and Mr. Foster's feet. And Mr. Giancarlio, which is sort of a cheerful slap in the back, before he says, like a few weeks ago, that the next man...

**Vosk Small English 0.15**

mills is sort of garden heaven nice and smooth was more he's the with of his newspaper monkeys oh yeah said it oh the series you this man

### SpectralGate noise profile 95%

**Whisper Small**

Who knows, but there's a sort of up-guarding Adam in this, and there's his exquisite, it is, as natural as a video quality. With the gift of pasta's landscape and the smile of a much-needed little pumpkin, he could pass his feet. And if you turn the collar up, there's this little, cute little star in the back. Before he says, I want to continue my career like that. That's right. Next man.

**Whisper Large-v3-Turbo**

The nails, which is, are a sort of up-guard-an-atom, and the music is exquisite, either as a national and a video of poetry. Mr. Griff Foster's landscape, a smile-up, and a much-neasin-a-may-day, often, he could plow his teeth. And Mr. Gentaglio uses a little cheerful stat in the back, before he says, I've got Okay, next man.

**Vosk Small English 0.15**

what else is sort of uprising added uses of national average it could live off his landscape we're much nice in the future and polio is history that he days ago that next man

### RNNoise 100%

**Whisper Small**

Inels, at least, are a sort of upright and adamant convention. In addition, it's the spirit of those fellows, natural, epiphenial, and volatil. If the Buddha thought these lines fit, it's a matter of much use in measure with the fountain of the fruit of his teeth. In the history of the philia, he sees that if he feels stuck in the back, before he says about him to be in the specific bed, Much man.

**Whisper Large-v3-Turbo**

He knows, which is a sort of up-guards and adamant conviction, in using his discuser to the U.S. Pharaoh's natural epithelial evolution. It's the book of philosophy's landscape, which is an angle, and we much need to see in the middle of the book of theology's teeth. In the history of the collier, he sees sort of a true first step in the back, before he says, from the beginning to be, that next man

**Vosk Small English 0.15**

he knows transparent was sort of up to and adam it's unicyclists views of was balanced national it's the book fought for these known speak the language of much needs usually something conference differences and used to foleo insisted would choose from start back and forty servants fab much man

### DeepFilterNet3 80%

**Whisper Small**

Who knows if those cars were the up-guards in Adam and Kate, and Macy's exquisite figures as a national and opinion on the quality. Mr. Brits lost his landscape, which is a narrow and much-needed image of what the state-of-the-art class used to be. In Mr. Jim Collier, he used to sit at a cheap, no-star in the back, before he says I'm going to continue my business with that. next man

**Whisper Large-v3-Turbo**

Who knows, in case, are a sort of up-guard-in-advent in case, and makes his exquisite figures as a national epidemiology. Mr. British Foster's landscape is a smile-up, and is much in the same nature of the fact that he's stuck across his feet. In Mr. John Collier, he's just sitting a cheerful star in the back, before he says I'm going to jump here and I'm going to hit the tab. The next man!

**Vosk Small English 0.15**

what else is sort of uprising adamant a nuisance visit to do this national and even though he's good with asked his landscape one of these monkeys an invasion he can use to to call you insisted it goes on before these years ago you the next man

### DeepFilterNet3 100%

**Whisper Small**

Who knows if those are sort of up-guards and adamant in things? A nation's explicit figure is found as national at the feet of all of us. Mr. Britt Foster's landscape is very much in synonyms with the flowers of his feet. In Mr. John Collier's, he says that if he does write in a book, and both he says are done in the beginning, That next man

**Whisper Large-v3-Turbo**

Who knows that these are a sort of up-guard and adamant in his animation's exquisite figure which follows Matthew Epidemiol, however. Mr. British Foster's landscape is very much in the same nature of the fact that if it's left of Foster's speech, and Mr. John Collier, he's just sort of a cheap-to-strike in a The next man.

**Vosk Small English 0.15**

he knows thing as far as snorted up garden adamant intense emotions schools have begun it's allies much know have been on on it mr bush fosters lanes to spend a lot of the much insulin vision the floods and mr june fabio insisted it to treat nice it bobby series of them into believing that next man

### Notch -> DeepFilterNet3 100%

**Whisper Small**

Who knows if those are sort of up-guards and adamant in things? In nations, it is a bigger challenge than I feel at the beginning of the politics. Mr. Britt Foster's landscape is now on the march in the southern Asia, with more than 60,000 students. In his return following him, he is just sitting at the end of the story in the back. Before he says about him being a bit bad. Next man!

**Whisper Large-v3-Turbo**

Who knows if there are a sort of up-guard and adamant in those, and mentions exquisite figures as a national opinion on the politics? Mr. British Foster's landscape, a smile on the emotions in the nature of the fact that it affects Mr. Foster's students. In Mr. John Collier, it's just sort of a cheap-dose line in the back, before he says, like a The next man.

**Vosk Small English 0.15**

he knows if thing is not was snorted up garden adamant infants and munitions schism between it's always nice know ever been long on it mr bush fosters name's the snow know what i mean much to it's who smoke in the fives it's and usually june already have insisted it and three points or it he probably series of them be the next man
