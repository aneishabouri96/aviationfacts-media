#!/bin/bash
# Aloha 243 v2 with new sound mix (8.12.): background -6..-10 dB, deeper ducking under the voice, loudness -14 LUFS.
# Only swaps the audio of the finished master (video copied, no re-render). Run on the MacBook Pro.
set -e
cd "$(dirname "$0")/out"
ffmpeg -v error -y -i aloha243-endfassung-v2.mp4 -i ../ton/mix-full-v2ton.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest aloha243-endfassung-v2-ton2.mp4
cp aloha243-endfassung-v2-ton2.mp4 /Users/arian/Claude-Zentrale/Aloha243/
ffprobe -v error -show_entries format=duration:format=size -of csv=p=0 aloha243-endfassung-v2-ton2.mp4
