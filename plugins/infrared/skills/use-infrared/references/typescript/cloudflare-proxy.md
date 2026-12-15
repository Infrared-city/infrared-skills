# Production: keep the API key in a proxy (Cloudflare Worker)

Keep `INFRARED_API_KEY` on the server. A browser user can read the app
bundle and `VITE_*` variables. Start with the
[cookbook proxy app](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/cloudflare-proxy)
and its [map client](map-grid.md). Use the same proxy during development.

## Protect the token budget

1. Check the user's session and budget before you accept a run.
   Each visitor who can start a run can spend your tokens.
2. Forward only the paths the SDK calls. Check the method too.
   Add the key on the server. Use the cookbook app for the details.
3. If a call gets HTTP 403, check the sign-in and the requested path
   before you change the list of allowed calls.
4. Test that a signed-out visitor cannot start a job. Show the planned
   price to signed-in users and set a cap for each run.

## Local and hosted apps

Keep the development server on localhost. A server that listens on the
network can let other devices spend your tokens. Keep local secrets out
of version control. For a hosted Worker, use a Worker secret.

The same rules apply to other hosts. See
[Serve many users](https://infrared.city/docs/sdk/#serve-many-users).
