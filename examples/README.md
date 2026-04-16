# Example Files

This directory contains sample input and output files.

## Files

- `W176565291.json` - Sample OpenAlex metadata JSON
- `W176565291.xml` - Sample TEI XML (GROBID output)
- `W176565291_output.json` - Sample converted output

## Testing

```bash
cd ..
python tei_to_biodiversity_json.py \
  examples/W176565291.json \
  examples/W176565291.xml \
  examples/test_output.json
```

Compare `test_output.json` with `W176565291_output.json` to verify the converter works correctly.
