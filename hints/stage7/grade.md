## Hint 1

Check the easy failures first, then split on the type of `expected`:

1. `expected is None`: fail.
2. `answer` empty or only spaces: fail.
3. `expected` is an `int` or `float`: look at the numbers in the answer.
4. Otherwise `expected` is text: look for it in the answer.

Every branch returns a dict with `"passed"` and a `"reason"`.

## Hint 2

`NUMBER.findall(answer)` returns the numbers as text, such as `["1,234.5", "5"]`. Turn each into a float after removing the commas:

```python
float(text.replace(",", ""))
```

The allowed difference is the larger of `0.01` and 1% of `abs(expected)`:

```python
abs(value - expected) <= max(0.01, 0.01 * abs(expected))
```

For text, compare lowercase with lowercase: `expected.lower() in answer.lower()`. In the reason for a failed number, list the numbers you found, so a person can see what the agent said.

## Hint 3

```python
def grade(answer: str, expected) -> dict:
    if expected is None:
        return {"passed": False, "reason": "no expected value to compare with"}
    if not answer or not answer.strip():
        return {"passed": False, "reason": "the answer is empty"}
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        found = NUMBER.findall(answer)
        for text in found:
            if abs(float(text.replace(",", "")) - expected) <= max(0.01, 0.01 * abs(expected)):
                return {"passed": True, "reason": f"found {text}, expected {expected}"}
        seen = ", ".join(found) if found else "none"
        return {"passed": False, "reason": f"no number within 1% of {expected} in the answer (numbers found: {seen})"}
    if str(expected).lower() in answer.lower():
        return {"passed": True, "reason": f"the answer contains {expected!r}"}
    return {"passed": False, "reason": f"the answer does not contain {expected!r}"}
```
