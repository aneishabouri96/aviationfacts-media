Current window Short (v4b source). shot.js starts its own local server (no http-server needed).
  npm install   (playwright chromium already installed on the M1)
  node shot.js frames 2,9,17
  node shot.js video out.mp4 30 19.7        # full v4b video (no audio), GPU
Audio mix (mix2.wav) is made on the cloud side; push out.mp4 to render/out/.
