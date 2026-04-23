# Known Constraints

- Bluetooth adapter behavior is still unknown
- ELM327 compatibility should be assumed loosely, not absolutely
- OP25 runtime health still depends on SDR/runtime state on each Pi (`rx.py` can launch yet fail later on SDR gain/device errors)
- display contract should remain simple and stable
