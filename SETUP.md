# Ready playlist setup

## Repository secrets

In your fork, open **Settings → Secrets and variables → Actions → Repository secrets**. Add or update `PLAYLIST_URL` with your source M3U URL. Add `EPG_URL` with an XMLTV `.xml` or `.xml.gz` URL to filter the guide; omit it to skip guide generation. `PROXY_URL` is also optional if stream checks from GitHub runners need a proxy.

## Allow workflow pushes

Open **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**. Save the setting so the scheduled workflow can update generated files.

## Playlist URL

Paste this URL into your IPTV player:

`https://githubusercontent.com<owner>/<repo>/<branch>/out/playlist.m3u`

Raw URLs work directly in IPTV players on public forks. Private forks require a token or GitHub Pages. Public forks expose the resulting working stream URLs.

## Optional proxy

Add a `PROXY_URL` repository secret with your HTTP proxy URL if GitHub runner IPs hit geoblocks. The workflow passes it to `iptv-checker` with `-x`.
