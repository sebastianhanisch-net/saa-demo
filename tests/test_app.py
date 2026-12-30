"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = 180
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_experiment_and_lshaped_buttons_render_their_results():
    at = _fresh_app()
    labels = [b.label for b in at.button]
    at.button[labels.index("Experiment starten (ca. 30 Sekunden)")].click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert any("Lücke Mittel (%)" in str(df.value.columns.tolist()) for df in at.dataframe)
    labels = [b.label for b in at.button]
    at.button[labels.index("L-Shaped rechnen")].click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert any("Mehrfachschnitt" in str(df.value.to_dict()) for df in at.dataframe)


def test_verdict_does_not_call_a_hit_optimal_value_a_deception():
    """S = 100, Ziehung 19: der Optimalwert der Stichprobe trifft den wahren Wert (Fehler -0,003 %)."""
    at = _fresh_app()
    at.slider(key="s_slider").set_value(100)
    at.number_input(key="draw_input").set_value(19)
    at.run(timeout=TIMEOUT)
    text = " ".join(i.value for i in at.info)
    assert "Der Plan wackelt, die Kosten kaum" in text
    assert "eigentliche Täuschung" not in text
    assert "nahe am wahren Wert" in text
