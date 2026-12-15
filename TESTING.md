# Converter regression tests

Run the standard-library regression tests from the repository root:

```sh
python -m unittest discover -s tests -v
```

The resource tests replace PyMuPDF and pdf2docx with test doubles. They check document/converter/writer cleanup on success and failure, HTML title escaping, and propagation of conversion errors. Plain-text HTML export uses real temporary files.

The media tests replace the ffmpeg process. They check noninteractive, no-overwrite invocation, Unicode and spaced paths, existing-file preservation, replacement of undecodable diagnostic bytes via subprocess configuration, and bounded failure messages.

These checks do not require optional conversion packages. They do not establish PDF rendering quality, actual ffmpeg codec support, LibreOffice behavior, desktop UI behavior, or 3D model validity. Run representative real conversions with the relevant dependencies installed before releasing changes to those engines.

Output naming still avoids existing paths by adding a numeric suffix. ffmpeg also refuses an output created after the name was selected; it does not overwrite that file or wait for interactive input.
