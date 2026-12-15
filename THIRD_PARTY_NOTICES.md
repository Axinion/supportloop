# Third-party components

SupportLoop uses the upstream licenses of its dependencies. This notice does not assign a new license to the project's own source.

| Component | Upstream license / source |
| --- | --- |
| React, Vite, Radix Slot | MIT; pinned JavaScript dependency metadata is in package-lock.json |
| TypeScript | Apache-2.0 |
| FastAPI / annotated-doc | MIT; annotated-doc 0.0.4 is a required small dependency of the tested FastAPI security update |
| Starlette / python-dotenv | BSD-3-Clause; installed package metadata records their upstream licenses |
| pip / setuptools (build and local tooling) | MIT; pinned separately in apps/api/requirements-tooling.txt |
| Lucide React icons | ISC |
| DM Sans font | SIL Open Font License 1.1; complete font copyright/license in [licenses/DM-Sans-OFL.txt](licenses/DM-Sans-OFL.txt) |
| Vosk API / small-en-us-0.15 model | Apache-2.0; [official model catalog](https://alphacephei.com/vosk/models) identifies the selected model and license |
| eSpeak NG in the Linux image | GPL-3.0-or-later; [upstream copying terms](https://github.com/espeak-ng/espeak-ng/blob/master/COPYING). The unmodified distribution package is invoked as a subprocess; preserve its notices/source obligations when distributing an image. |
| macOS development speech | Operating-system facility used locally, not redistributed in the Linux image |

The source archive excludes installed dependencies and model binaries; installers retrieve pinned packages/assets from their upstream sources. Keep dependency and distribution notices with redistributed builds. The bundled Supabase CA is a public trust certificate, not a credential or private key.
