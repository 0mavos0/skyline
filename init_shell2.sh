sudo ./init_shell.sh
./scripts/run_op25.sh --print-command
python3 scripts/test_audio_endpoints.py --list-only
python3 scripts/test_audio_endpoints.py --device default:CARD=vc4hdmi0
python3 scripts/test_audio_endpoints.py --device default:CARD=vc4hdmi1
ls -l /dev/bus/usb/*/*
groups
cd /opt/op25/gr-op25_repeater/apps && /usr/bin/python3 rx.py --args rtl -T /home/karl/skyline/op25_configs/trunk.tsv -q -2 -V -X -l http:127.0.0.1:65532 -O plughw:Loopback,0,0 -w -u 23456
