# versa
Two texts go in, and versa lays them out side by side with every added, removed and changed line coloured.

I wrote it because I kept reaching for a heavyweight merge tool just to answer "what is different between these two config files?" Versa does that one job and gets out of your way.

## Questions people ask first

### What does it look like?

Two panes, left and right, scrolling together. Every line of the left text lines up with its counterpart on the right, and gaps are padded with grey so nothing drifts out of alignment. Colours tell you what happened:

| Colour | Meaning |
|--------|---------|
| Green | Line exists only on the right (added) |
| Red | Line exists only on the left (removed) |
| Yellow | Line is present on both sides but differs (changed) |
| Grey | Padding where the other side has an extra line |

### How do I load things?

Press **Open A** or **Open B** to pick a file. Or copy some text anywhere on your computer and press the **Paste** button next to the side you want it on. You can mix: a file on the left, clipboard text on the right. The comparison runs the moment both sides have something in them, and again whenever either changes.

### How do I jump between differences?

Use **Next change** and **Previous change**, or the keyboard. Navigation wraps around, so Next on the last difference takes you back to the first. The status line at the bottom tells you which change you are on, for example "Change 2 of 5".

### What does Ignore whitespace do?

It collapses runs of spaces and tabs, and trims line ends, before comparing. A line like `a  b` then matches `a b`. The panes still show your original text untouched, only the matching rule is relaxed. This is handy after a re-indent or when a file has trailing spaces.

### Can I save the result?

Yes. **Export unified diff** writes a standard patch-style file with `---`, `+++` and `@@` headers, readable by `patch`, `git apply` and most code review tools. The headers use the file names you loaded, or "pasted A" and "pasted B" for clipboard text.

## A few ways I use it

- **Before and after a config edit.** Paste the old settings on the left, the new on the right, and step through the yellow lines to confirm you touched only what you meant to.
- **Checking a generated file.** Open last week's output and today's output. If the status line says "0 changes", you are done; otherwise Next change walks you through each surprise.
- **Reviewing a re-indented source file.** Tick Ignore whitespace and the sea of yellow shrinks to the lines whose words actually moved.
- **Making a patch for a colleague.** Compare, then export. The resulting file is plain text and can be pasted straight into an email or a ticket.

When both sides are identical the panes simply show the text with no colour, and the status line reports zero changes.

## Install and run

Straight from the source:

```
python3 app.py
```

Or download `versa.pyz` from the Releases page and run it:

```
python3 versa.pyz
```

The panes are drawn with plain Tk text widgets, so a Python 3.8+ install that includes Tk is the only prerequisite. Linux distributions that package Tk separately need `python3-tk` from their package manager; the python.org builds for Windows and macOS carry it already. There are no third-party packages to install.

## Keys

| Keys | What happens |
|------|--------------|
| F3 or Ctrl+G | Jump to the next change |
| Shift+F3 or Ctrl+Shift+G | Jump to the previous change |
| Ctrl+S | Export the unified diff |

The mouse wheel scrolls both panes at once, and so does the scrollbar between them.

## What gets remembered

Two small things, saved when you close the window: the folder you last opened a file from, and whether Ignore whitespace was ticked. They live in `state.json` here:

- Linux and macOS: `~/.config/versa/`
- Windows: `%APPDATA%\versa\`

Your file contents are never stored.

## Honest limitations

- The panes are read-only views. To change a file, edit it in your editor and reload it in versa.
- Only whole lines are compared. A changed line is shown in yellow, but the exact characters inside it are not highlighted.
- Matching uses the standard library's `difflib`, which is good but not identical to what git produces. On unusual inputs the two may pair up lines differently.
- Files are read as UTF-8; undecodable bytes are replaced with a placeholder character. Binary files are not a sensible thing to open here.
- Huge files (tens of thousands of lines with many changes) can take several seconds, since the comparison runs on the main thread.
- Ignore whitespace affects the on-screen comparison only. The exported diff always reflects the raw text.
- The three-way merge, folder comparison and word-level highlighting you may be used to from bigger tools are not included.

## Troubleshooting

If the window fails to open with a complaint about `tkinter`, your Python has no Tk. If lines look misaligned, switch to a monospaced system font; versa asks Tk for its fixed-width default, which is usually fine but not on every minimal Linux install. If the Paste button says the clipboard has no text, copy something first; images and files are not supported.

## Roadmap

- Highlight the exact characters that differ inside a yellow line.
- Reload both files with a single key press.
- Drag and drop of files onto the panes, where Tk allows it.
- Optional context lines in the export.

## License

MIT.
