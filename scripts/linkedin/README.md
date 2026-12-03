# LinkedIn post publisher

A small Dockerized command-line tool that publishes text, link, or image posts
to a personal LinkedIn profile. It uses LinkedIn's "Share on LinkedIn" API:

- [Share on LinkedIn guide](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin)
- [OAuth 2.0 authorization code flow](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow)

The script can also wait until a future time and then publish. LinkedIn's API
has no native "schedule this post" field, so scheduling is done by keeping the
process alive until the target time. See [Scheduling](#scheduling) for the
tradeoffs and for a cron-based alternative that is more reliable for long
delays.

## What you need

- A LinkedIn account and a LinkedIn Page (the Developer Portal asks you to
  associate your app with a page).
- A LinkedIn Developer app.
- The **Share on LinkedIn** product, which grants `w_member_social`.
- The **Sign In with LinkedIn using OpenID Connect** product, which grants
  `openid profile`. This lets the script turn your token into a person URN
  automatically.
- Docker.

## Get credentials

### 1. Create a LinkedIn app

1. Open the [LinkedIn Developer Portal](https://www.linkedin.com/developers/apps)
   and choose **Create app**.
2. Fill in the app name, LinkedIn Page, logo, and legal agreement. If you do
   not have a page, create one first.
3. Open the **Settings** tab and verify the app if the portal asks you to.

### 2. Add the products and scopes

1. Open the **Products** tab.
2. Add **Share on LinkedIn**. This grants `w_member_social`.
3. Add **Sign In with LinkedIn using OpenID Connect**. This grants
   `openid profile`.
4. If a product needs review, wait until it is approved before continuing.

Adding products changes the scopes available to the app. If you later add a
product, authenticate again so the new scopes are included in the token.

### 3. Configure the redirect URL and copy the client credentials

1. Open the **Auth** tab.
2. Under **Redirect URLs**, add:

   ```text
   https://localhost:8765/callback
   ```

   LinkedIn requires redirect URLs to use HTTPS. The URL must match exactly:
   no trailing slash, query string, or fragment, unless you use the same
   variation everywhere.
3. Copy the **Client ID** and **Client Secret** into your `.env` file. Never
   commit the secret.

If the Developer Portal refuses `localhost`, use an HTTPS tunnel instead:

```bash
ngrok http 8765
```

Register `https://<your-subdomain>.ngrok-free.app/callback` in the portal, set
`LINKEDIN_REDIRECT_URI` to the same value in `.env`, and run the auth command
with `--no-tls` (ngrok terminates HTTPS and forwards plain HTTP to the
container).

### 4. Create the env file

From the repository root:

```bash
cp scripts/linkedin/.env.example scripts/linkedin/.env
chmod 600 scripts/linkedin/.env
```

Fill in at least `LINKEDIN_CLIENT_ID` and `LINKEDIN_CLIENT_SECRET`.

### 5. Get an access token

There are two options.

**Option A: use the auth helper (recommended).** It runs the OAuth flow, writes
the token and person URN back to the env file, and lets you re-authenticate
when the token expires.

```bash
docker build \
  --build-arg UID="$(id -u)" \
  --build-arg GID="$(id -g)" \
  -t linkedin-post scripts/linkedin

docker run --rm -it \
  --env-file scripts/linkedin/.env \
  -p 8765:8765 \
  -v "$PWD:/work" -w /work \
  linkedin-post auth --write-env scripts/linkedin/.env
```

The build args make the container user match your host user so it can write
back to `scripts/linkedin/.env`. If you rebuild without them and see permission
errors, rebuild with the args or add `--user "$(id -u):$(id -g)"` to the run
command.

Open the printed URL if the browser does not open automatically. The local
callback uses a self-signed certificate, so the browser will warn about
`https://localhost:8765`; choose **Advanced** and continue. When the browser
lands on "Authorization received", return to the terminal.

If you already have an authorization code, exchange it without starting the
callback server:

```bash
docker run --rm -it \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post auth --code "AQ..." --write-env scripts/linkedin/.env
```

**Option B: use the Developer Portal token generator.** Open the
[token generator](https://www.linkedin.com/developers/tools/oauth/token-generator),
select the scopes `openid profile w_member_social`, and copy the access token
into `LINKEDIN_ACCESS_TOKEN` in `.env`. Run `whoami` to check it. If the token
does not include `openid`, the script cannot look up your person URN; set
`LINKEDIN_PERSON_URN` manually (it looks like `urn:li:person:abc123`).

Access tokens last about 60 days. Programmatic refresh tokens are available
only to approved partners, so most self-serve apps need to authenticate again
when the token expires. Check who the token belongs to with:

```bash
docker run --rm \
  --env-file scripts/linkedin/.env \
  linkedin-post whoami
```

If your app has a refresh token, you can exchange it for a new access token:

```bash
docker run --rm \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post refresh --write-env scripts/linkedin/.env
```

## Publish a post

All commands below run from the repository root. Mounting the repository at
`/work` lets the container read text and image files using paths relative to
your checkout.

### Text only

```bash
docker run --rm -it \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post publish --text "Hello from the LinkedIn API."
```

Read the text from a file instead:

```bash
docker run --rm -it \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post publish --text-file post.txt
```

You can also pipe text in with `--text -`:

```bash
printf 'Hello from the LinkedIn API.\n' | docker run --rm -i \
  --env-file scripts/linkedin/.env \
  linkedin-post publish --text -
```

### Link share

```bash
docker run --rm -it \
  --env-file scripts/linkedin/.env \
  linkedin-post publish \
    --text "A post with a link preview." \
    --url "https://shaisachs.com/" \
    --title "Shai Sachs" \
    --description "Writing about software, APIs, and AI."
```

### Image post

LinkedIn accepts JPG, PNG, and GIF images up to 5 MB. The recommended feed size
is 1200x627. Prepare images with the repository's LinkedIn image helper if you
want:

```bash
.opencode/skills/linkedin-post/scripts/prepare-linkedin-image.sh \
  source.jpg img/linkedin/2026-07-14-slug.jpg
```

Then publish:

```bash
docker run --rm -it \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post publish \
    --text-file post.txt \
    --image img/linkedin/2026-07-14-slug.jpg \
    --image-title "Optional title" \
    --image-description "Optional description"
```

A post can have either an uploaded image or a link preview, not both.

### Visibility, dry runs, and limits

- `--visibility PUBLIC` is the default. Use `--visibility CONNECTIONS` for
  first-degree connections only.
- `--dry-run` prints the JSON payload without calling LinkedIn. It does not
  upload the image.
- Post text is capped at 3,000 characters. The API rate limit is about 150
  requests per day per member.
- The self-serve product publishes to a **personal profile**. Organization
  pages use a different product and scope (`w_organization_social`).

## Scheduling

LinkedIn's Share API does not accept a publish time, so `--at` makes the script
wait locally and then publish:

```bash
docker run --rm -it \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post publish \
    --text-file post.txt \
    --at "2026-07-14 09:30" \
    --timezone America/New_York
```

`--at` accepts ISO 8601. If the value has no timezone, `--timezone` is used;
without it, the container's local timezone is used. Set `TZ` in `.env` if you
want the container's local time to be something other than UTC.

To run it unattended, start a detached container. Use `--restart on-failure`
rather than `unless-stopped` so a successful post does not start again:

```bash
docker run -d --name linkedin-scheduled \
  --restart on-failure \
  --env-file scripts/linkedin/.env \
  -v "$PWD:/work" -w /work \
  linkedin-post publish \
    --text-file post.txt \
    --at "2026-07-14 09:30" \
    --timezone America/New_York
```

Watch it with `docker logs -f linkedin-scheduled`. Successful scheduled posts
are recorded in `.linkedin-post-state.json` (relative to the working directory)
so a container restart does not publish the same post twice. Use `--no-state`
to disable that check, or `--state-file` to choose another location.

**Caveats:**

- The container must stay running until the target time. If it is killed, the
  schedule is lost unless the restart policy brings it back.
- Access tokens expire after about 60 days. A post scheduled beyond that needs
  a refresh token or a new token before it runs.
- For long or important schedules, cron (or a CI scheduler) is more reliable
  than a sleeping container. Invoke the publish command at the target time
  without `--at`:

  ```cron
  30 9 14 7 * cd /path/to/repo && docker run --rm \
    --env-file scripts/linkedin/.env \
    -v "$PWD:/work" -w /work \
    linkedin-post publish --text-file post.txt >> linkedin.log 2>&1
  ```

## Troubleshooting

| Symptom | Likely cause and fix |
| --- | --- |
| `401 Unauthorized` | Token is expired or invalid. Run `auth --write-env ...` or generate a new token. |
| `403 Forbidden` | Missing product or scope. Add **Share on LinkedIn** and **Sign In with LinkedIn using OpenID Connect**, then re-authenticate. |
| `422 Unprocessable Entity` | Text over 3,000 characters, a malformed URL, or an unsupported image. |
| `Redirect_uri doesn't match` | The redirect URI passed to `auth` must exactly match the HTTPS URL in the **Auth** tab. |
| Localhost redirect rejected | Use an HTTPS tunnel such as ngrok and run `auth --no-tls`. |
| `Token lacks openid` or no author found | Set `LINKEDIN_PERSON_URN` manually, or add the OpenID Connect product and re-authenticate. |
| Image upload fails | Check the file is under 5 MB and is a supported JPG, PNG, or GIF. |
| Browser warns about the certificate | Expected with the local self-signed HTTPS callback. Continue to localhost. |

## Files

| File | Purpose |
| --- | --- |
| `linkedin_post.py` | CLI for publishing, OAuth, token refresh, and `whoami`. |
| `Dockerfile` | Python 3.12 image with `requests`, `openssl`, and the script. |
| `requirements.txt` | Python dependencies. |
| `.env.example` | Template for credentials and defaults. |
| `test_linkedin_post.py` | Unit tests for payload building, scheduling, and env updates. |

Run the tests without Docker:

```bash
python3 -m unittest discover -s scripts/linkedin -v
```

## Security notes

- Keep `scripts/linkedin/.env` private. It is ignored by git and the auth helper
  sets it to mode `600`.
- Do not put client secrets or access tokens on the command line; they can show
  up in shell history and process lists. Use the env file.
- An access token can post as you. If it leaks, revoke the app's access from
  your LinkedIn account and generate a new token.
