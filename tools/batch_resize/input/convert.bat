for %%f in (*.heic *.heif) do (
  ffmpeg -y -i "%%~ff" -q:v 2 "%%~dpnf.jpg"
)

pause