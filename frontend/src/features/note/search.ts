/** The note page's search params: `?edit=1` opens it in edit mode (a new note from a link). */

export interface NoteSearch {
  edit?: 1;
}

export function validateNoteSearch(search: Record<string, unknown>): NoteSearch {
  return Number(search.edit) === 1 ? { edit: 1 } : {};
}
