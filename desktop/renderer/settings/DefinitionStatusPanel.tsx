import type { JSX } from "react";

import type {
  DefinitionStatusResult,
  DefinitionVersion,
} from "../../shared/protocol/v1-methods";

/** Properties of the definition status panel. */
export interface DefinitionStatusPanelProps {
  /** The definition status from `categories.definition.status` or the last reload. */
  readonly status: DefinitionStatusResult;
  /** The recorded versions, newest first. */
  readonly versions: readonly DefinitionVersion[];
  /** The outcome message of the last reload, or null. */
  readonly reloadMessage: string | null;
  /** True while a request is in flight; disables Reload. */
  readonly busy: boolean;
  /** Called when the user clicks Reload. */
  readonly onReload: () => void;
}

/**
 * Show the active category definition, its validation issues, the Reload action, and
 * the recorded versions.
 *
 * @param props The component properties.
 * @returns The panel.
 */
export function DefinitionStatusPanel({
  status,
  versions,
  reloadMessage,
  busy,
  onReload,
}: DefinitionStatusPanelProps): JSX.Element {
  const { active, last_validation: validation } = status;
  return (
    <section aria-labelledby="settings-definition-heading">
      <h3 id="settings-definition-heading">Category definition</h3>
      <dl>
        <dt>Source</dt>
        <dd>{active.source}</dd>
        <dt>Content hash</dt>
        <dd>{active.content_hash}</dd>
        <dt>Categories</dt>
        <dd>{active.category_count}</dd>
        <dt>Groups</dt>
        <dd>{active.group_count}</dd>
        <dt>Working copy</dt>
        <dd>{status.working_copy_path}</dd>
      </dl>
      <button type="button" disabled={busy} onClick={onReload}>
        Reload definition
      </button>
      {reloadMessage === null ? null : <p>{reloadMessage}</p>}
      {validation.valid ? (
        <p>The working copy is valid.</p>
      ) : (
        <ul aria-label="Validation issues">
          {validation.issues.map((issue) => (
            <li key={`${issue.code}:${issue.element_path}:${issue.reason}`}>
              {issue.code} at {issue.element_path}: {issue.reason}
            </li>
          ))}
        </ul>
      )}
      <table aria-label="Definition versions">
        <thead>
          <tr>
            <th scope="col">Recorded</th>
            <th scope="col">Source</th>
            <th scope="col">Categories</th>
            <th scope="col">Groups</th>
            <th scope="col">Content hash</th>
          </tr>
        </thead>
        <tbody>
          {versions.map((version) => (
            <tr key={version.content_hash}>
              <td>{version.recorded_at}</td>
              <td>{version.source}</td>
              <td>{version.category_count}</td>
              <td>{version.group_count}</td>
              <td>{version.content_hash}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
