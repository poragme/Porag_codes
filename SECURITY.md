# Security policy

Porag Codes is a desktop editor that runs local files you open, and can run them as your user when
you press **F5**. Things worth knowing:

- It makes **no network requests** and has **no telemetry**.
- It runs whatever file you tell it to run, with your own permissions — same as a terminal would.
- It never asks for or stores root credentials. Installing the `.deb` is the only step that needs
  `sudo`, and that is your package manager's job.
- Settings are stored in `~/.config/porag-codes/config.json`.

## Reporting a vulnerability

Please open a private report via the repository's **Security → Report a vulnerability** tab, or
email the maintainer. Include version (`poragcodes --version`), distro, and steps to reproduce.
You will get an answer as soon as possible; please give a reasonable window before disclosing
publicly.
