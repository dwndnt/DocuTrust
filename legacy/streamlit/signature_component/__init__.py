from pathlib import Path

import streamlit.components.v1 as components


_signature_position = components.declare_component(
    "signature_position",
    path=str(Path(__file__).parent),
)
_signature_pad = components.declare_component(
    "signature_pad",
    path=str(Path(__file__).parent / "pad"),
)


def signature_position(image_data, initial_x, initial_y, width_pct, height_pct, signature_data, key):
    return _signature_position(
        image_data=image_data,
        initial_x=initial_x,
        initial_y=initial_y,
        width_pct=width_pct,
        height_pct=height_pct,
        signature_data=signature_data,
        key=key,
        default={"x": initial_x, "y": initial_y},
    )


def signature_pad(key):
    return _signature_pad(key=key, default={})
