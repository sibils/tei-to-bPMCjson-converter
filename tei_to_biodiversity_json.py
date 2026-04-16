#!/usr/bin/env python3
"""
OpenAlex TEI to BiodiversityPMC JSON Converter

Converts OpenAlex TEI XML + metadata JSON into BiodiversityPMC JSON format
Compatible with SIBiLS JATS parser format (process_xml.py)

Usage:
    python tei_to_biodiversity_json.py <metadata.json> <tei.xml> <output.json>
    
Example:
    python tei_to_biodiversity_json.py W176565291.json W176565291.xml output.json
"""

import json
import xml.etree.ElementTree as ET
import sys
import re
from typing import Dict, List, Optional
from pathlib import Path


class TEIToBiodiversityConverter:
    """Convert OpenAlex TEI XML + metadata JSON to BiodiversityPMC JSON"""
    
    def __init__(self):
        self.block_id = []
        
    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def remove_namespaces(self, tree):
        """Remove XML namespace prefixes"""
        for elem in tree.iter():
            if '}' in elem.tag:
                elem.tag = elem.tag.split('}', 1)[1]
        return tree
    
    def extract_text(self, elem) -> str:
        """Extract all text from XML element"""
        if elem is None:
            return ""
        return self.clean_text(''.join(elem.itertext()))
    
    def build_id(self) -> str:
        """Build hierarchical ID like '1.2.3'"""
        return '.'.join(str(n) for n in self.block_id)
    
    def convert_inverted_abstract(self, inverted_index: Dict) -> str:
        """Convert OpenAlex inverted abstract to plain text"""
        if not inverted_index:
            return ""
        word_positions = []
        for word, positions in inverted_index.items():
            for pos in positions:
                word_positions.append((pos, word))
        word_positions.sort(key=lambda x: x[0])
        return ' '.join(word for _, word in word_positions)
    
    def extract_affiliations(self, metadata: Dict) -> List[Dict]:
        """Extract affiliations from metadata"""
        affiliations = []
        seen = set()
        
        for authorship in metadata.get('authorships', []):
            for inst in authorship.get('institutions', []):
                name = inst.get('display_name', '')
                country = inst.get('country_code', '')
                if name and name not in seen:
                    aff = {
                        'name': f"{name}, {country}" if country else name,
                        'id': f"aff{len(affiliations) + 1}"
                    }
                    affiliations.append(aff)
                    seen.add(name)
        
        return affiliations
    
    def extract_authors(self, metadata: Dict) -> List[Dict]:
        """Extract authors from metadata"""
        authors = []
        
        for authorship in metadata.get('authorships', []):
            author_data = authorship.get('author', {})
            name = author_data.get('display_name', '')
            
            if not name:
                continue
            
            # Split name
            parts = name.split()
            if len(parts) >= 2:
                first_name = ' '.join(parts[:-1])
                last_name = parts[-1]
            else:
                first_name = ""
                last_name = name
            
            initials = ''.join(p[0] for p in parts if p)
            
            aff_ids = []
            for i, inst in enumerate(authorship.get('institutions', []), 1):
                if inst.get('display_name'):
                    aff_ids.append(f"aff{i}")
            
            author = {
                'name': name,
                'first_name': first_name,
                'last_name': last_name,
                'initials': initials,
                'affiliations': aff_ids
            }
            authors.append(author)
        
        return authors
    
    def extract_keywords(self, metadata: Dict) -> List[str]:
        """Extract keywords from metadata"""
        keywords = []
        
        for kw in metadata.get('keywords', []):
            if isinstance(kw, dict):
                keywords.append(kw.get('display_name', ''))
            else:
                keywords.append(str(kw))
        
        for concept in metadata.get('concepts', [])[:5]:
            name = concept.get('display_name', '')
            if name and name not in keywords:
                keywords.append(name)
        
        return [k for k in keywords if k]
    
    def parse_tei_body(self, tei_root) -> List[Dict]:
        """Parse TEI body sections"""
        sections = []
        body = tei_root.find('.//body')
        if body is None:
            return sections
        
        self.block_id = [1]
        
        # Find all divs (may be nested, we flatten them)
        for div in body.findall('.//div'):
            section = self.parse_section(div, level=1)
            if section:
                sections.append(section)
                self.block_id[0] += 1
        
        return sections
    
    def parse_section(self, div, level: int) -> Optional[Dict]:
        """Parse a single TEI div"""
        title_elem = div.find('head')
        title = self.extract_text(title_elem) if title_elem is not None else ""
        
        if title and re.match(r'^(table|figure|fig|eq|equation)\s*\d+', title, re.IGNORECASE):
            title = ""
        
        section_id = self.build_id()
        
        section = {
            'id': section_id,
            'title': title,
            'level': level,
            'implicit': False,
            'label': '',
            'tag': 'sec',
            'contents': []
        }
        
        self.block_id.append(0)
        
        for elem in div:
            if elem.tag == 'head':
                continue
            
            if elem.tag == 'p':
                self.block_id[-1] += 1
                para = self.parse_paragraph(elem)
                if para:
                    section['contents'].append(para)
            
            elif elem.tag == 'figure':
                self.block_id[-1] += 1
                fig = self.parse_figure(elem)
                if fig:
                    section['contents'].append(fig)
        
        self.block_id.pop()
        
        return section if section['contents'] else None
    
    def parse_paragraph(self, p_elem) -> Dict:
        """Parse TEI paragraph"""
        sentences = p_elem.findall('.//s')
        
        if sentences:
            text = ' '.join(self.extract_text(s) for s in sentences)
        else:
            text = self.extract_text(p_elem)
        
        return {
            'id': self.build_id(),
            'tag': 'p',
            'text': text
        }
    
    def parse_figure(self, fig_elem) -> Dict:
        """Parse TEI figure"""
        label = ""
        caption = ""
        
        label_elem = fig_elem.find('label')
        if label_elem is not None:
            label = self.extract_text(label_elem)
        
        figdesc = fig_elem.find('figDesc')
        if figdesc is not None:
            caption = self.extract_text(figdesc)
        
        return {
            'id': self.build_id(),
            'tag': 'fig',
            'label': label,
            'caption': caption,
            'graphics': [],
            'media': []
        }
    
    def convert(self, metadata_file: str, tei_file: str, output_file: str):
        """Convert metadata JSON + TEI XML to BiodiversityPMC JSON"""
        print(f"Converting {Path(tei_file).name}...")
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        tree = ET.parse(tei_file)
        tei_root = tree.getroot()
        self.remove_namespaces(tei_root)
        
        doc = {}
        
        work_id = metadata.get('id', '').split('/')[-1]
        doc['_id'] = work_id
        doc['pmcid'] = ''
        doc['pmid'] = ''
        doi = metadata.get('doi') or ''
        doc['doi'] = doi.replace('https://doi.org/', '') if doi else ''
        
        doc['title'] = metadata.get('title', '')
        
        abstract_inverted = metadata.get('abstract_inverted_index', {})
        doc['abstract'] = self.convert_inverted_abstract(abstract_inverted)
        
        doc['publication_date'] = metadata.get('publication_date', '')
        doc['pubyear'] = str(metadata.get('publication_year', ''))
        
        # Journal
        primary_loc = metadata.get('primary_location') or {}
        source = primary_loc.get('source') or {}
        doc['journal'] = source.get('display_name', '')
        doc['issn_print'] = ''
        doc['issn_electronic'] = ''
        
        # Volume/Issue/Pages
        biblio = metadata.get('biblio') or {}
        doc['volume'] = str(biblio.get('volume') or '')
        doc['issue'] = str(biblio.get('issue') or '') if biblio.get('issue') else ''
        doc['start_page'] = str(biblio.get('first_page') or '')
        doc['end_page'] = str(biblio.get('last_page') or '')
        doc['medline_pgn'] = f"{doc['start_page']}-{doc['end_page']}" if doc['start_page'] and doc['end_page'] else ''
        
        doc['article_type'] = metadata.get('type', '')
        
        lang = metadata.get('language', '')
        doc['language'] = lang[:2] if lang else ''
        
        oa_info = metadata.get('open_access', {})
        doc['license_href'] = oa_info.get('oa_url', '')
        
        doc['affiliations'] = self.extract_affiliations(metadata)
        doc['authors'] = self.extract_authors(metadata)
        doc['keywords'] = self.extract_keywords(metadata)
        
        body_sections = []
        
        self.block_id = [1]
        if doc['title']:
            title_section = {
                'id': '1',
                'title': 'Title',
                'level': 1,
                'implicit': True,
                'label': '',
                'tag': 'title',
                'contents': [{
                    'id': '1.1',
                    'tag': 'p',
                    'text': doc['title']
                }]
            }
            body_sections.append(title_section)
            self.block_id[0] = 2
        
        if doc['abstract']:
            abstract_section = {
                'id': str(self.block_id[0]),
                'title': 'Abstract',
                'level': 1,
                'implicit': False,
                'label': '',
                'tag': 'abstract',
                'contents': [{
                    'id': f"{self.block_id[0]}.1",
                    'tag': 'p',
                    'text': doc['abstract']
                }]
            }
            body_sections.append(abstract_section)
            self.block_id[0] += 1
        
        tei_sections = self.parse_tei_body(tei_root)
        body_sections.extend(tei_sections)
        
        doc['body_sections'] = body_sections
        doc['back_sections'] = []
        doc['float_sections'] = []
        
        doc['figures_in_body'] = sum(1 for s in body_sections for c in s.get('contents', []) if c.get('tag') == 'fig')
        doc['tables_in_body'] = 0
        doc['paragraphs_in_body'] = sum(1 for s in body_sections for c in s.get('contents', []) if c.get('tag') == 'p')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)
        
        print(f"  ✓ Created {output_file}")
        print(f"    - Sections: {len(body_sections)}")
        print(f"    - Paragraphs: {doc['paragraphs_in_body']}")
        print(f"    - Figures: {doc['figures_in_body']}")
        
        return doc


def main():
    if len(sys.argv) != 4:
        print("Usage: python tei_to_biodiversity_json.py <metadata.json> <tei.xml> <output.json>")
        print()
        print("Example:")
        print("  python tei_to_biodiversity_json.py W176565291.json W176565291.xml output.json")
        sys.exit(1)
    
    metadata_file = sys.argv[1]
    tei_file = sys.argv[2]
    output_file = sys.argv[3]
    
    if not Path(metadata_file).exists():
        print(f"Error: Metadata file not found: {metadata_file}")
        sys.exit(1)
    
    if not Path(tei_file).exists():
        print(f"Error: TEI file not found: {tei_file}")
        sys.exit(1)
    
    converter = TEIToBiodiversityConverter()
    converter.convert(metadata_file, tei_file, output_file)
    
    print()
    print("✅ Conversion complete!")


if __name__ == '__main__':
    main()
