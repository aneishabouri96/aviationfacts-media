Gimli Glider long video – full compositor (film.html, renderAt(t), 3D shots via iframes 3d/index.html).
Mac render: cd render/gimli-film && npm i three@0.170.0 (and playwright as on Aloha) ; (cd 3d && ln -sf ../node_modules node_modules)
node shot.js video gimli-v1-video.mp4 30 494
ffmpeg -i gimli-v1-video.mp4 -i gimli-ton-v1.wav -c:v copy -c:a aac -b:a 192k -shortest gimli-rohschnitt-v1.mp4
