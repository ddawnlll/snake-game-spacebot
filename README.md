## Snake

Simple pygame snake game with keyboard controls, score tracking, and lightweight persistence.

### Run tests

```bash
python3 -m unittest
```

### Best score persistence

The game stores `best_score` in `best_score.json`. Loaded values are sanitized so only non-negative integers are accepted; malformed, missing, or invalid values fall back to `0`.
