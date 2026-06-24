# Credit estimate reference

Use this to give the user a rough cost **before** generating. These are ballpark
figures — always read live cost with `models_explore action=get model_id=<id>` when
precision matters, and report the real spend from `balance` (before − after).

One-time per video (the bibles — built first, then reused on later videos):
| Asset                               | Tool / model     | Rough credits |
|-------------------------------------|------------------|---------------|
| Character reference (per character) | `soul_cast`      | low–medium    |
| Location reference (per location)   | `soul_location`  | low           |

Per scene (typical 720p–1080p, ~6s clip):
| Asset            | Tool / model                  | Rough credits |
|------------------|-------------------------------|---------------|
| Video clip       | `seedance_2_0` (std)          | medium–high   |
| Voiceover line   | `text2speech_v2_elevenlabs`   | low           |

Per video (once):
| Music bed       | audio model (runtime pick) | low–medium |
| Virality check  | `virality_predictor`       | low         |

Rule of thumb: a 5-scene video ≈ (chars × Soul Cast) + (locations × Soul Location)
+ (5 × Seedance clip) + (5 × VO) + music. The bibles are a one-time cost — reuse the
same `cast/`/`locations/` references on the next video and you only pay for new scenes.
Higher resolution, 4k, and longer clips cost more. Always show the estimate as a range
and let the user trim scenes or reuse references to cut cost.
