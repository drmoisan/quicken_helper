import { useState, type JSX } from "react";

/** Properties of TagEditor. */
export interface TagEditorProps {
  /** The split position, which names the input and the button. */
  readonly position: number;
  /** The split's current tag; an empty string means no tag. */
  readonly tag: string;
  /** Whether the editor is disabled (a task or another action is running). */
  readonly disabled: boolean;
  /** Called with the entered tag when the user sets it. */
  readonly onSave: (tag: string) => void;
}

/**
 * An input for the tag of one split with a Set button (SB19, SB20). The entered text is
 * sent as typed: the sidecar strips it, clears the override for an empty tag, and rejects
 * `/`, `:`, and control characters with -32602.
 *
 * @param props The editor properties.
 * @returns The editor.
 */
export function TagEditor({
  position,
  tag,
  disabled,
  onSave,
}: TagEditorProps): JSX.Element {
  const [value, setValue] = useState(tag);
  const name = `split ${String(position)}`;
  return (
    <span>
      <label>
        {`Tag for ${name}`}
        <input
          type="text"
          value={value}
          disabled={disabled}
          onChange={(event) => {
            setValue(event.target.value);
          }}
        />
      </label>
      <button
        type="button"
        disabled={disabled}
        onClick={() => {
          onSave(value);
        }}
      >
        {`Set tag for ${name}`}
      </button>
    </span>
  );
}
