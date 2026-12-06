import { useState, type JSX } from "react";

/** Properties of CategoryEditor. */
export interface CategoryEditorProps {
  /** The item description, which names the input and the button. */
  readonly description: string;
  /** The item's current category, or null when it has none. */
  readonly category: string | null;
  /** Whether the editor is disabled (a task or another action is running). */
  readonly disabled: boolean;
  /** Called with the trimmed category when the user saves it. */
  readonly onSave: (category: string) => void;
}

/**
 * An input for the category of one order item with a Save button (SB23). The sidecar
 * validates the name against the category list; an empty name cannot be saved.
 *
 * @param props The editor properties.
 * @returns The editor.
 */
export function CategoryEditor({
  description,
  category,
  disabled,
  onSave,
}: CategoryEditorProps): JSX.Element {
  const [value, setValue] = useState(category ?? "");
  const trimmed = value.trim();
  return (
    <span>
      <label>
        {`Category for ${description}`}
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
        disabled={disabled || trimmed === ""}
        onClick={() => {
          onSave(trimmed);
        }}
      >
        {`Save category for ${description}`}
      </button>
    </span>
  );
}
