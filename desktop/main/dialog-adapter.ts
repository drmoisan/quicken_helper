import { isJsonObject } from "../shared/protocol/json-rpc";
import type { DialogFileFilter, DialogPort } from "./ports";

/** The file dialogs the IPC handlers call, over options the renderer supplied. */
export interface FileDialogs {
  /** Show an open dialog; resolves to the selected paths, or null when canceled. */
  openFile(
    options: Readonly<Record<string, unknown>>,
  ): Promise<string[] | null>;
  /** Show a save dialog; resolves to the selected path, or null when canceled. */
  saveFile(options: Readonly<Record<string, unknown>>): Promise<string | null>;
}

/** Return `value` when it is a string, otherwise undefined. */
function optionalString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

/**
 * Read the well-formed filters of a renderer options object; malformed entries are skipped.
 *
 * @param value The `filters` value the renderer sent.
 * @returns The filters in the shape Electron accepts, or undefined when there are none.
 */
function readFilters(value: unknown): DialogFileFilter[] | undefined {
  if (!Array.isArray(value)) {
    return undefined;
  }
  const filters: DialogFileFilter[] = [];
  // Keep each filter with a string name and an array of string extensions.
  for (const entry of value) {
    if (
      isJsonObject(entry) &&
      typeof entry.name === "string" &&
      Array.isArray(entry.extensions)
    ) {
      filters.push({
        name: entry.name,
        extensions: entry.extensions.filter(
          (extension): extension is string => typeof extension === "string",
        ),
      });
    }
  }
  return filters;
}

/** Copy the title, default path, and filters that are well formed. */
function commonOptions(options: Readonly<Record<string, unknown>>): {
  title?: string;
  defaultPath?: string;
  filters?: DialogFileFilter[];
} {
  const title = optionalString(options.title);
  const defaultPath = optionalString(options.defaultPath);
  const filters = readFilters(options.filters);
  return {
    ...(title === undefined ? {} : { title }),
    ...(defaultPath === undefined ? {} : { defaultPath }),
    ...(filters === undefined ? {} : { filters }),
  };
}

/**
 * Create the file dialogs over a DialogPort (Electron `dialog` for the main window).
 *
 * @param port The dialog port.
 * @returns The open and save dialog functions.
 */
export function createFileDialogs(port: DialogPort): FileDialogs {
  return {
    openFile: async (options) => {
      const result = await port.showOpenDialog({
        ...commonOptions(options),
        properties:
          options.multiple === true
            ? ["openFile", "multiSelections"]
            : ["openFile"],
      });
      return result.canceled ? null : result.filePaths;
    },
    saveFile: async (options) => {
      const result = await port.showSaveDialog(commonOptions(options));
      return result.canceled || result.filePath === undefined
        ? null
        : result.filePath;
    },
  };
}
