Test render (window Short, browser 3D). On the Mac:
  npm install && npx playwright install chromium
  npx http-server -p 8792 -s . &
  node shot.js frames 2,9,17          # check frames chk_*.jpg
  node shot.js video test.mp4 30 3    # 3-second benchmark, prints time
GPU=0 forces CPU (swiftshader) for comparison.
