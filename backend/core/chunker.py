import re
from models.github import DiffChunk
from services.github_service import EXTENSION_LANGUAGE_MAP

MAX_CHUNK_LINES = 100

def get_language(file_path: str) -> str:
    for ext, lang in EXTENSION_LANGUAGE_MAP.items():
        if file_path.endswith(ext):
            return lang
    return "text"

def chunk_diff(diff: str) -> list[DiffChunk]:
    chunks = []

    # Split by file headers
    file_pattern = re.compile(r'^diff --git a/(.+?) b/(.+?)$', re.MULTILINE)
    file_matches = list(file_pattern.finditer(diff))

    if not file_matches:
        return []

    for i, match in enumerate(file_matches):
        file_path = match.group(2)
        start = match.start()
        end = file_matches[i + 1].start() if i + 1 < len(file_matches) else len(diff)
        file_diff = diff[start:end]

        language = get_language(file_path)
        lines = file_diff.split('\n')

        if len(lines) <= MAX_CHUNK_LINES:
            chunks.append(DiffChunk(
                file_path=file_path,
                language=language,
                content=file_diff,
                start_line=0,
                end_line=len(lines),
                chunk_index=len(chunks)
            ))
        else:
            # Split by hunks (@@) for large files
            hunk_pattern = re.compile(r'^@@.*?@@', re.MULTILINE)
            hunk_matches = list(hunk_pattern.finditer(file_diff))

            if not hunk_matches:
                # Just split by line count
                for j in range(0, len(lines), MAX_CHUNK_LINES):
                    chunk_lines = lines[j:j + MAX_CHUNK_LINES]
                    chunks.append(DiffChunk(
                        file_path=file_path,
                        language=language,
                        content='\n'.join(chunk_lines),
                        start_line=j,
                        end_line=j + len(chunk_lines),
                        chunk_index=len(chunks)
                    ))
            else:
                for k, hunk in enumerate(hunk_matches):
                    hunk_start = hunk.start()
                    hunk_end = hunk_matches[k + 1].start() if k + 1 < len(hunk_matches) else len(file_diff)
                    hunk_content = file_diff[hunk_start:hunk_end]
                    hunk_lines = hunk_content.split('\n')

                    chunks.append(DiffChunk(
                        file_path=file_path,
                        language=language,
                        content=hunk_content,
                        start_line=k * MAX_CHUNK_LINES,
                        end_line=k * MAX_CHUNK_LINES + len(hunk_lines),
                        chunk_index=len(chunks)
                    ))

    return chunks
