from pathlib import Path
import re


SECTION_PATTERN = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$", re.MULTILINE)


def load_policy_sections(policy_dir: str | Path) -> list[dict]:
    """
    Load Markdown policy documents and split them into numbered sections.

    Each section retains its document ID, section number, title and text.
    """
    policy_path = Path(policy_dir)

    if not policy_path.exists():
        raise FileNotFoundError(f"Policy directory not found: {policy_path}")

    sections = []

    for file_path in sorted(policy_path.glob("*.md")):
        content = file_path.read_text(encoding="utf-8")

        matches = list(SECTION_PATTERN.finditer(content))

        for index, match in enumerate(matches):
            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(content)

            section_text = content[start:end].strip()

            sections.append({
                "doc_id": file_path.stem,
                "section": match.group(1),
                "title": match.group(2),
                "text": section_text,
            })

    if not sections:
        raise ValueError(
            f"No numbered policy sections found in {policy_path}"
        )

    return sections
