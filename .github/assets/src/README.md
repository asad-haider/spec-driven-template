# Image sources

HTML sources for the PNGs in `.github/assets/`. Edit the HTML, then re-render at the exact size:

```bash
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"   # or google-chrome / chromium on Linux
cd .github/assets/src
for spec in workflow:1600,900 banner:2560,800 social-preview:1280,640; do
  name=${spec%%:*}; size=${spec#*:}
  "$CHROME" --headless=new --hide-scrollbars --force-device-scale-factor=1 \
    --window-size="$size" --screenshot="../$name.png" "file://$PWD/$name.html"
done
```

`social-preview.png` is uploaded by hand in the repository's Settings → Social preview.
