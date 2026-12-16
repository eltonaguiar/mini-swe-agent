# Lone-surrogate UnicodeEncodeError fix (2026-12-16)

Upstream issue: https://github.com/SWE-agent/mini-swe-agent/issues/1116

## What was broken

On Windows with Python 3.14 and `PYTHONIOENCODING=utf-8`, a lone UTF-16
surrogate (U+D800..U+DFFF) in model or tool text ends `mini` with:

```
UnicodeEncodeError: 'utf-8' codec can't encode characters in position 3346-3347: surrogates not allowed
```

Two places raise:

- `rich.console.Console.print` encodes stdout with `errors="strict"`.
- `DefaultAgent.save()` calls `path.write_text(json.dumps(data, indent=2))`
  with strict errors, so the `finally: self.save(...)` call drops the
  trajectory.

Without `PYTHONIOENCODING`, a legacy cp1252 console raises `'charmap' codec
can't encode ...` for any non-ASCII character. Setting `PYTHONIOENCODING=utf-8`
only changes the error to the surrogate message above.

## What changed

- `src/minisweagent/utils/text.py` (new): `contains_surrogate`,
  `clean_surrogates` (joins valid pairs, writes U+FFFD for lone surrogates,
  never raises), `safe_write_text`.
- `src/minisweagent/__init__.py`: sets `PYTHONIOENCODING=utf-8` when unset and
  reconfigures stdout/stderr with `encoding="utf-8", errors="replace"` at
  import.
- `src/minisweagent/agents/default.py`: `save()` sanitizes the JSON and writes
  with `encoding="utf-8", errors="replace"`.
- `src/minisweagent/agents/interactive.py`: `console.print(clean_surrogates(content), ...)`.
- `src/minisweagent/agents/utils/prompt_user.py`: adds a lazy
  `_LazyPromptSession` (no Win32Output at import time, fixing
  `NoConsoleScreenBufferError` in pipes/CI) and returns `clean_surrogates(r)`.
- `src/minisweagent/run/mini.py`: cleans the task string from `--task`.
- `tests/utils/test_text.py` (new): 8 unit tests for `clean_surrogates`,
  `contains_surrogate`, and `safe_write_text`.

## How it was verified

- `python -m py_compile` on all six touched files: exit 0.
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=src python -m pytest tests/utils/test_text.py -o addopts="" -p no:cacheprovider -q`: 8 passed.
- Subprocess with `PYTHONIOENCODING` unset and the fork on `PYTHONPATH`:
  `sys.stdout.encoding=utf-8, errors=replace`, `sys.stdout.write("x \ud83d y")`
  prints `x ? y` and exits 0; `clean_surrogates("a \ud83d b \ud83d\ude00")`
  returns `'a \ufffd b \U0001f600'`.
- The installed pip copy (2.4.6) was validated earlier with
  `_surrogate_patch/validate_patch.py`: `ALL CHECKS PASSED` (14 checks,
  including a fake-model `DefaultAgent.run()` loop and `save()`).

Paper only, no live model run. The final user-facing check is a real `mini`
run on the patched environment.
