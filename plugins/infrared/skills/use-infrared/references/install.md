# Install the SDK

Use these test releases in a project environment. Check the package in
the same environment that runs the script.

## Python

Use Python 3.9 or later. The `geodata` extra lets you read public data.

```bash
python -m pip install --pre -i https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ "infrared-sdk[geodata]==1.3.0rc4"
python -m pip show infrared-sdk
```

A `uv` environment can lack pip. Use this command in the active environment.

```bash
uv pip install --index https://test.pypi.org/simple/ "infrared-sdk[geodata]==1.3.0rc4"
```

Check that the version matches the install command. In Rhino, also check
`infrared_sdk.__file__` to see which copy the host loaded.

## TypeScript

Use Node.js 18 or later. In an empty project, run `npm init -y`.
Set `GITHUB_TOKEN` in your environment to a token with package read access.
Add these lines to the project `.npmrc`. Keep the placeholder as written
so that the file contains no secret.

```ini
@infrared-city:registry=https://npm.pkg.github.com
//npm.pkg.github.com/:_authToken=${GITHUB_TOKEN}
```

```bash
npm install @infrared-city/infrared-sdk@1.3.0-next.4
npm ls @infrared-city/infrared-sdk
```

Check that the version matches the install command. If you read Parquet data
(public buildings), also install the optional peers `hyparquet` and
`hyparquet-compressors`.

## Before the first run

Get a key from the [platform](https://platform.infrared.city/dashboard?tab=subscription).
Load `INFRARED_API_KEY` from the environment in your script or backend.
Keep it out of browser code and logs. Anyone with the key can spend tokens.
Set `INFRARED_BASE_URL` only
if Infrared gave you a different endpoint.

Start with [Python](python/quickstart.md) or [TypeScript](typescript/quickstart.md).
For existing projects, check the [migration table](migrating.md).
