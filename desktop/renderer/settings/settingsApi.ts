import type { InvokeOutcome } from "../../shared/ipc/bridge-api";
import type {
  DefinitionReloadResult,
  DefinitionStatusResult,
  ProfileGetResult,
  ProfileSetParams,
  ValidationResultDocument,
  VersionsListResult,
} from "../../shared/protocol/v1-methods";

/**
 * The narrow port through which the settings view reaches the six `categories.*`
 * methods. Every call resolves to an outcome and never rejects.
 */
export interface SettingsApi {
  /** `categories.definition.status`. */
  readonly definitionStatus: () => Promise<
    InvokeOutcome<DefinitionStatusResult>
  >;
  /** `categories.definition.reload`. */
  readonly reloadDefinition: () => Promise<
    InvokeOutcome<DefinitionReloadResult>
  >;
  /** `categories.definition.validation`. */
  readonly definitionValidation: () => Promise<
    InvokeOutcome<ValidationResultDocument>
  >;
  /** `categories.versions.list`. */
  readonly listVersions: () => Promise<InvokeOutcome<VersionsListResult>>;
  /** `categories.profile.get`. */
  readonly getProfile: () => Promise<InvokeOutcome<ProfileGetResult>>;
  /** `categories.profile.set`. */
  readonly setProfile: (
    params: ProfileSetParams,
  ) => Promise<InvokeOutcome<ProfileSetParams>>;
}
