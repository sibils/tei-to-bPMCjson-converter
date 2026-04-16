# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-04-14

### Added
- Initial release
- TEI to BiodiversityPMC JSON converter
- Batch conversion script
- Support for OpenAlex metadata extraction
- Full-text parsing from GROBID TEI
- Section filtering (removes GROBID artifacts)
- Abstract reconstruction from inverted index
- Author and affiliation extraction
- Keyword extraction from concepts
- Comprehensive documentation
- Example files

### Features
- Single file conversion: `tei_to_biodiversity_json.py`
- Batch processing: `batch_convert_tei_to_json.py`
- Compatible with SIBiLS JATS parser format
- Handles edge cases (None values, missing fields)
- No external dependencies (stdlib only)

### Tested
- Validated on 40 OpenAlex TEI files
- 100% success rate after bug fixes
- Output compatible with BiodiversityPMC pipeline
