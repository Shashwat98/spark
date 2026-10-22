/**
 * The dock's quick log (SCREENS.md §2.5, design-system.md §7): type, press Enter, and it's
 * saved as a quick log without opening a sheet. The field clears and keeps focus; the
 * toast says "Logged" with Undo. Empty input + Enter does nothing. Works offline: it's a
 * local write like any other. Beside it, the capture "+", the one primary on Today (tap:
 * Thought; long press: the last-used type).
 */

import { useRef, useState } from "react";

import { TextField } from "../../components/Input";
import { showToast } from "../../lib/toast";
import { CaptureButton } from "../capture/CaptureButton";
import { quickLog } from "./data";

export function QuickLog({ id }: { id: string }) {
  const [text, setText] = useState("");
  const field = useRef<HTMLInputElement>(null);
  return (
    <form
      className="flex items-center gap-3"
      onSubmit={async (event) => {
        event.preventDefault();
        const undo = await quickLog(text);
        if (!undo) return;
        setText("");
        field.current?.focus();
        showToast("Logged", () => void undo());
      }}
    >
      <TextField
        ref={field}
        id={id}
        label="Quick log"
        hideLabel
        className="min-w-0 flex-1"
        placeholder="What happened?"
        autoComplete="off"
        enterKeyHint="send"
        maxLength={5000}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <CaptureButton variant="primary" />
    </form>
  );
}
