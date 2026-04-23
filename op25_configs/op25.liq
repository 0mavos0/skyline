settings.log.stdout.set(true)
settings.log.level.set(3)
settings.log.unix_timestamps.set(false)

# Read OP25 from ALSA loopback (capture side is usually hw:Loopback,1)
src = input.alsa(device="plughw:Loopback,1,0")

# Make it resilient and force stereo for all outputs
src = mksafe(src)
src = audio_to_stereo(src)

# Icecast
output.icecast(
  %mp3(bitrate=32, samplerate=22050, stereo=true),
  host="192.168.2.139", port=65534,
  user="source", password="57h2oxygwhk79rcupwwmkdv",
  mount="/hcps.op25", description="op25", genre="Public Safety",
  src
)

# Local monitor (optional if OP25 is already playing locally)
output.alsa(device="plughw:0,0", id="local_monitor", src)
