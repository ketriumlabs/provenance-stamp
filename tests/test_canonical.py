from __future__ import annotations

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from stamp.canonical import canonical_json

json_scalars = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(min_value=-(10**12), max_value=10**12),
    st.text(max_size=30),
)


def json_values(max_leaves: int = 10):
    return st.recursive(
        json_scalars,
        lambda children: st.one_of(
            st.lists(children, max_size=5),
            st.dictionaries(st.text(min_size=1, max_size=10), children, max_size=5),
        ),
        max_leaves=max_leaves,
    )


@given(st.dictionaries(st.text(min_size=1, max_size=10), json_values()))
def test_canonical_json_stable_across_dict_ordering(d: dict) -> None:
    shuffled = dict(reversed(list(d.items())))
    assert canonical_json(d) == canonical_json(shuffled)


@given(st.dictionaries(st.text(min_size=1, max_size=10), json_values()))
def test_canonical_json_round_trips(d: dict) -> None:
    assert json.loads(canonical_json(d).decode("utf-8")) == d


def test_canonical_json_sorts_keys() -> None:
    assert canonical_json({"b": 1, "a": 2}) == b'{"a":2,"b":1}'


def test_canonical_json_rejects_floats() -> None:
    with pytest.raises(TypeError, match="floats are not allowed"):
        canonical_json({"x": 1.5})
