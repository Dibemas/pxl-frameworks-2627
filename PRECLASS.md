# Before class: Programming Frameworks (Monday 7 December, 18:00)

This is the message you received on Teams before the lesson.

You need **Docker** on your laptop. Install it before class: there is no time for it during the lesson, and on Windows it sometimes needs a restart.

## Windows: Docker Desktop

Guide: https://docs.docker.com/desktop/setup/install/windows-install/

- Docker runs on WSL 2. The installer asks to turn it on; choose *Use WSL 2*.
- Virtualisation must be enabled in the BIOS/UEFI (it usually is).

## Mac (Apple Silicon and Intel): Rancher Desktop

Guide and download: https://docs.rancherdesktop.io/getting-started/installation

- Pick the `.dmg` for your processor: Apple Silicon (M1–M5) or Intel. You find it under  → About This Mac.
- Important, after the first start: *Preferences → Container Engine* → choose **dockerd (moby)**. Otherwise the `docker` command does not work.
- You may turn Kubernetes off (*Preferences → Kubernetes*); it saves memory.
- Already have Docker Desktop on your Mac? Keep it, nothing to change. Do not install both side by side.

## Test (all systems), in a terminal

```bash
docker run hello-world
docker compose version
```

Both must work without errors. Also make sure you have at least **5 GB** of free disk space.

Keep the Python environment from Kristof's notebooks ready as well; we use it for Labs 1 to 3. At the start of class we download a ready-made Docker image for Lab 4.

Does it not work? Let us know on Teams, with a screenshot of the error (after asking your AI assistant first, of course).
