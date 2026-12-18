# Security policy

sled-stream handles a ShieldNet installation's PSK and talks to devices on the
network, so we treat a weakness in it as a security issue. Thank you for
reporting one responsibly.

## Reporting a vulnerability

**Do not open a public issue, pull request or discussion for a vulnerability.**
Report it privately through GitHub's private vulnerability reporting: open the
repository's **Security** tab and choose **Report a vulnerability**. Only the
maintainers see the report, and we can discuss it, prepare a fix and publish an
advisory there before the details become public.

Please include:

- the commit or version, and the command or file;
- what an attacker can do, and from where (on the network without the PSK, as
  the device, through a layout file or a video source, ...);
- the steps, input or proof of concept that reproduces it;
- the impact as you understand it, and any fix you suggest.

We aim to acknowledge a report within a few working days, to keep you informed
while we investigate and fix it, and to credit you in the advisory unless you
prefer otherwise. Please give us a reasonable time to release a fix before
disclosing the issue publicly.

## Scope

In scope: the code in this repository, in particular

- PSK handling: reading the PSK file, its mode check, and key material left in
  memory;
- how layout files and command-line arguments are parsed and checked;
- how sources are turned into ffmpeg arguments;
- how answers from the device are handled.

Out of scope:

- weaknesses in pyshieldnet, which are reported to
  [pyshieldnet](https://github.com/shieldled/pyshieldnet), and in the protocol
  itself, which are reported to
  [shieldnet-protocol](https://github.com/shieldled/shieldnet-protocol) (report
  them there the same way);
- vulnerabilities in other dependencies, ffmpeg included, unless this
  repository uses them unsafely (report those upstream);
- `--same-host` and `--emulate`, which turn off the own-address check and are
  documented as for testing on one machine;
- a video source you choose to open: ffmpeg reads whatever file or URL you give
  it;
- denial of service by flooding the network;
- attacks that need the PSK.

## Supported versions

Security fixes go into the `master` branch and the next release.
