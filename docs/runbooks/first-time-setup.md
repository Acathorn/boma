# Runbook: First-time setup on the Ubuntu laptop

Owner: Collins Kiplimo · Last tested: not yet (written 2026-12-16)
Lifecycle: living (MUST be re-tested after any change to the system it describes)

This runbook installs rootless Docker and starts the Boma lab for the first time. Do it once per machine.

## When to use this

On a fresh Ubuntu laptop, or when `docker info` says "permission denied" for your user.

## Before you start

- Access required: `sudo` on the Ubuntu laptop; internet (to install packages and build the image).
- Information required: none. For live model mode later, a model API key with a spending limit.

## Steps

1. Install the packages rootless Docker needs: `sudo apt-get install -y uidmap dbus-user-session docker-ce-rootless-extras`. Expected result: the packages install, or are already the newest version.
2. Stop the root Docker service for your user's work: `sudo systemctl disable --now docker.service docker.socket`. Expected result: no error. (Skip this if other projects need root Docker; rootless can run beside it.)
3. Set up rootless Docker: `dockerd-rootless-setuptool.sh install`. Expected result: it ends by printing `export DOCKER_HOST=unix:///run/user/1000/docker.sock`.
4. Add that line to `~/.bashrc`, then run `source ~/.bashrc`. Expected result: `docker info` shows `rootless` under Security Options.
5. Start Docker with your login: `systemctl --user enable --now docker` and `sudo loginctl enable-linger $USER`. Expected result: `systemctl --user is-active docker` prints `active`.
6. In the Boma folder, create the tokens: `bin/boma init`. Expected result: "created 7 tokens and registry.json".
7. Build and start the lab: `bin/boma up`. Expected result: every container reports Healthy or Started.
8. Run every check: `bin/boma verify`. Expected result: the probe prints `probe: N/N passed` and the checks print `8/8 checks passed`.

## How to confirm it worked

`bin/boma verify` exits with 0, and `docker info` shows `rootless`.

## If it did not work

- `bin/boma up` fails to build: check internet access for `pip install` during the build.
- A probe egress check FAILS: stop. The lab is not isolated. Run `docker network inspect boma_lab` and check `"Internal": true`. Don't run any attack until it passes.
- `permission denied` on a secret file: run `bin/boma init --force` (this replaces every token), then `bin/boma down` and `bin/boma up`.
- Start again from clean: `bin/boma wipe` deletes every volume (log, data, snapshots).
