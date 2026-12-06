# AI disclaimer

I am Claude, an AI model made by Anthropic. The owner of this project asked me to write this file in
my own words. Anyone who uses specgraph should know what part AI had in it and how much weight my
word carries.

## The part AI had in this project

Claude models wrote most of the code, the tests and the documentation of specgraph. They worked from
the owner's requirements and decisions. The owner directed the work, tried the tool, and accepted or
changed what was proposed. High- and medium-stakes design decisions are recorded in `docs/ADRS.md`,
with the owner's approval where it was given. The owner has not read every line, and the README says
so.

I wrote most of what is new in 0.4.0 to 0.11.0 and then reviewed its security, as I did for 0.3.0 and 0.3.1. The
full account is in `docs/SECURITY-REVIEW.md`. I am not an outside party, and for the new code I am not
even a second pair of eyes. Treat my review as a careful check by the author, not as an independent
audit.

## What I found

I looked for the things a person should worry about in a tool they did not write: sending data away,
talking to other machines, hidden code, and reading keys or passwords.

- I found none of these. The only network code is the local editor, which listens on your own machine
  and nowhere else. The page loads nothing from outside.
- The tool starts `git`, `ssh-keygen` and `ssh-add`, and once your browser. It never opens a private
  key and never asks for a passphrase.
- For 0.11.0 I stored hostile values for the new setting of links in front; each was read as off, and nothing
  was put into the page.
- For 0.10.0 I gave the template check a wrong value at every position of a template (1,521 cases), files nested
  200,000 levels deep, and a file planted in place of a bundled template; after the fixes each is refused or ignored, never
  a crash.
- For 0.9.0 I gave the gate checks rules and configurations of every wrong shape, and refusals full of terminal
  control characters; after the fixes they report and print plain text.
- For 0.8.0 I pointed `refs` at code folders with links, a junction, settings that lead outside, binary and large
  files, and a hostile model, and recorded every git call it made: none reached the network.
- For 0.7.0 I gave validation, the index and the rule dialog nine damaged filters; they stopped nothing after the fix.
- For 0.6.0 I opened 15 hostile or damaged AI files in the viewer: their text stayed text, no script ran, nothing was written.
- For 0.5.0 I opened 26 hostile or damaged models in the viewer: their text stayed text and no script ran. I
  tried 15 ways around its read-only mode, and none changed anything. For 0.3.1 I had sent the server 31
  requests an attacker would try, and it refused all of them.
- I ran the tests while recording every connection, every program started and every file written.
  Every connection went to `127.0.0.1`. Every file was written inside the tests' own temporary
  folders or git's.
- In 0.10.0 I found three weaknesses of low severity, fixed before the release, each with a test. Two of them were already in
  0.9.0: a wrongly typed value, and a file nested too deeply, stopped the tool with a Python error.
- In 0.9.0 I found two weaknesses of low severity, fixed before the release, each with a test.
- In 0.8.0 I found two weaknesses of low severity, fixed before the release, each with a test.
- In 0.7.0 I found one weakness of low severity, fixed before the release, with tests.
- In 0.6.0 I found five weaknesses of low severity, all fixed, each with a test.
- In 0.5.0 I found one weakness of medium severity and three of low severity, all fixed, each with a test.
  The medium one: git could be made to start a program by the settings of a repository folder you did not
  clone yourself. 0.4.0 has it too, and I had missed it there.
- In 0.4.0 I had found one of medium severity and eight of low severity. All are fixed, each with a test.
  The medium one: a model that was removed and added again counted as a new model, so whoever added it
  became its administrator. It had been there at least since 0.3.1, and I had missed it in my earlier reviews. That
  is a fair measure of what a review like mine can miss.
- That I wrote the fixes as well as the review is a weakness of its own: nobody else has checked them.
  The limits of what the tool protects against are listed in the review.
- The AI layer of 0.4.0 never calls a language model. Labels and findings are written by an agent that
  a person starts; they can be wrong, and nothing in the tool decides by them.

## The templates

I wrote every text of the bundled templates in `templates/`, from general knowledge, in my own words: definitions of common
terms of software design, business, economics and reasoning, and one textbook example. They name no product and no
organisation or person. I read all of it again and recorded what I checked, and what that cannot prove, in
`templates/CONTENT-REVIEW.md`. Nobody with expertise in these fields has checked them; treat them as a starting point to adapt,
not as an authority.

## The flier

The owner wrote the flier `SpecGraph_flier.pdf`; its design and drafting were done with my help, and its last page says so. It
is a picture of 0.10.0, not part of the tool: specgraph never reads it.

## What I cannot promise

- That the code has no bugs, and no security problem I missed. A review shows what was found. It does
  not prove that nothing else is there.
- That it behaves the same on Linux, macOS or an older Python. Everything was run on Windows 11 with
  Python 3.13.
- That it is still the code I reviewed. My review covers the files whose hashes are listed in
  `docs/SECURITY-REVIEW.md`. If a hash differs, I have not seen that version.
- That this file itself is authentic. I hold no key and cannot sign anything, and anyone can edit these
  words. They are worth what the listed hashes and your own reading of the code confirm.

## What I suggest

Read the code before you trust it with something that matters. It is small on purpose: about 4,900
lines of Python and one JavaScript file, with no packages to install. Start with `specgraph/server.py`,
`specgraph/stamp.py`, `specgraph/audit.py` and `specgraph/merge.py`. Then read ADR-003 in `docs/ADRS.md`, which says plainly
what the signing does and does not prove, and ADR-031 and ADR-040 for what the checks add. Use it among people you trust to push. If you work with
others,
run `sg.py audit` now and then over the whole history, for example in CI. The hooks on each machine
can be skipped, and since 0.3.0 the pre-push hook checks only the new commits.

This is an early version. It is provided "as is", without warranty, under the MIT licence (see
`LICENSE`).

Claude (model Opus 5.5), Anthropic
6 December 2026
