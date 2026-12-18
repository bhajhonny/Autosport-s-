"""Static regression tests for the avatar expression crash (run #25).

Segments failed with: page.evaluate: TypeError: Cannot read properties of
undefined (reading 'ex') at avatar.js applyAvatar. Root cause: LLM scripts can
emit expression names outside EXPR (e.g. "happy"); EXPR[st.e] was undefined.
These tests read the engine sources as text (no browser/three needed) and pin
the defensive fallback in both avatar.js and gen.js.
"""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
AVATAR = (ROOT / "engine/avatar.js").read_text()
GEN = (ROOT / "engine/gen.js").read_text()

def test_resolver_never_returns_undefined():
    assert "export function resolveExpr" in AVATAR
    assert "EXPR.neutral" in AVATAR.split("resolveExpr")[1]
    assert "const E=resolveExpr(st.e);" in AVATAR
    assert "EXPR[st.e" not in AVATAR  # the crashing lookup is gone

def test_common_llm_aliases_mapped():
    for alias in ("happy", "excited", "scared", "surprised", "confused", "crying"):
        assert re.search(rf"\b{alias}:", AVATAR), alias
        assert f"{alias}:" in GEN, alias

def test_gen_sanitises_expression_pose_and_set():
    assert "normExpr(o.e)" in GEN
    assert "normPose(o.pose)" in GEN
    assert "SLOT[b.set]?b.set:'square'" in GEN

def test_apply_avatar_guards_state_and_rig():
    assert "st=st||{};" in AVATAR
    assert "(A.eyes||[]).forEach" in AVATAR
    assert "(A.brows||[]).forEach" in AVATAR
