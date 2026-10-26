/**
 * The ⋯ menu (SCREENS §6.2 item 1): Rename, Change type, Move to area, Delete. A sheet,
 * like every other menu here. Delete has Undo and no confirmation (SCREENS §0). Changing
 * type is only among note, idea, topic and person (D-072).
 */

import { useLiveQuery } from "dexie-react-hooks";
import { type FormEvent, useState } from "react";

import { Button } from "../../components/Button";
import { Chip, ChipGroup } from "../../components/Chip";
import { TextField } from "../../components/Input";
import { Sheet } from "../../components/Sheet";
import { type SyncRow, getDB } from "../../lib/db";
import { CHANGEABLE_TYPES, typeWord } from "../../lib/notes";
import { showToast } from "../../lib/toast";
import { changeType, deleteNode, moveToArea, rename, undeleteNode } from "./actions";

type View = "menu" | "rename" | "type" | "area";

export function NoteMenu({
  node,
  open,
  onClose,
  onDeleted,
}: {
  node: SyncRow;
  open: boolean;
  onClose: () => void;
  onDeleted: () => void;
}) {
  const [view, setView] = useState<View>("menu");
  const [title, setTitle] = useState(String(node.title ?? ""));
  const areas = useLiveQuery(() => getDB().areas.filter((a) => !a.deleted_at && !a.archived_at).toArray(), []);
  const close = () => {
    setView("menu");
    onClose();
  };
  const canChangeType = (CHANGEABLE_TYPES as readonly string[]).includes(String(node.type));

  const submitRename = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim() || title.trim() === node.title) return close();
    const before = String(node.title);
    await rename(node.id, title);
    showToast("Renamed", () => void rename(node.id, before));
    close();
  };

  const titles: Record<View, string> = {
    menu: String(node.title),
    rename: "Rename",
    type: "Change type",
    area: "Move to area",
  };

  return (
    <Sheet open={open} onClose={close} title={titles[view]}>
      {view === "menu" && (
        <ul className="-mt-1" aria-label="Note actions">
          {[
            { label: "Rename", go: () => setView("rename") },
            ...(canChangeType ? [{ label: "Change type", go: () => setView("type") }] : []),
            { label: "Move to area", go: () => setView("area") },
          ].map((item) => (
            <li key={item.label} className="border-b border-line">
              <button type="button" className="type-body flex min-h-[52px] w-full items-center text-left" onClick={item.go}>
                {item.label}
              </button>
            </li>
          ))}
          <li>
            <button
              type="button"
              className="type-body flex min-h-[52px] w-full items-center text-left"
              onClick={async () => {
                await deleteNode(node.id);
                close();
                onDeleted();
                showToast("Deleted", () => void undeleteNode(node.id));
              }}
            >
              Delete
            </button>
          </li>
        </ul>
      )}
      {view === "rename" && (
        <form onSubmit={submitRename} className="space-y-3">
          <TextField label="Title" value={title} autoFocus maxLength={200} onChange={(e) => setTitle(e.target.value)} />
          <Button type="submit" disabled={!title.trim()}>
            Save
          </Button>
        </form>
      )}
      {view === "type" && (
        <ChipGroup label="Type">
          {CHANGEABLE_TYPES.map((type) => (
            <Chip
              key={type}
              selected={node.type === type}
              onClick={async () => {
                if (node.type !== type) {
                  const before = String(node.type);
                  await changeType(node.id, type);
                  showToast(`Now ${typeWord(type).toLowerCase()}`, () => void changeType(node.id, before));
                }
                close();
              }}
            >
              {typeWord(type)}
            </Chip>
          ))}
        </ChipGroup>
      )}
      {view === "area" && (
        <ChipGroup label="Area">
          {[{ id: null, name: "No area" }, ...(areas ?? []).map((a) => ({ id: a.id, name: String(a.name) }))].map(
            (area) => (
              <Chip
                key={area.id ?? "none"}
                selected={(node.area_id ?? null) === area.id}
                onClick={async () => {
                  const before = (node.area_id as string | null | undefined) ?? null;
                  if (before !== area.id) {
                    await moveToArea(node.id, area.id);
                    showToast("Moved", () => void moveToArea(node.id, before));
                  }
                  close();
                }}
              >
                {area.name}
              </Chip>
            ),
          )}
        </ChipGroup>
      )}
    </Sheet>
  );
}
