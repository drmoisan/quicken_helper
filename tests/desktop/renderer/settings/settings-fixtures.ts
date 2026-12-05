import type { InvokeOutcome } from "../../../../desktop/shared/ipc/bridge-api";
import type { SettingsApi } from "../../../../desktop/renderer/settings/settingsApi";
import type {
  DefinitionReloadResult,
  DefinitionStatusResult,
  DefinitionVersion,
  FamilyProfileDocument,
  ProfileGetResult,
  ValidationResultDocument,
} from "../../../../desktop/shared/protocol/v1-methods";

/** A valid validation result. */
export const VALID: ValidationResultDocument = { valid: true, issues: [] };

/** An invalid validation result with one issue. */
export const INVALID: ValidationResultDocument = {
  valid: false,
  issues: [
    {
      code: "unresolved_reference",
      element_path: "/MECECategories/Group[1]/@rule",
      reason: "no category matches 'Sample: Missing'",
    },
  ],
};

/** The active version of the fixtures. */
export const ACTIVE: DefinitionVersion = {
  content_hash: "a".repeat(64),
  recorded_at: "2025-06-01T12:00:00+00:00",
  category_count: 82,
  group_count: 18,
  source: "working_copy",
};

/** A second, older version. */
export const OLDER: DefinitionVersion = {
  content_hash: "b".repeat(64),
  recorded_at: "2025-05-20T08:30:00+00:00",
  category_count: 81,
  group_count: 18,
  source: "shipped_default",
};

/** The status result of the fixtures. */
export const STATUS: DefinitionStatusResult = {
  active: ACTIVE,
  working_copy_path:
    "C:/Users/user/AppData/Roaming/quicken_helper/categories-definition.xml",
  last_validation: VALID,
};

/** A profile with two children and one celebration date (invented dates). */
export const PROFILE: FamilyProfileDocument = {
  schema_version: 1,
  children: [
    { label: "child-1", gender: "female", birth_date: "2016-03-14" },
    { label: "child-2", gender: "male", birth_date: "2019-12-28" },
  ],
  celebration_dates: [{ month: 9, day: 10 }],
};

/** The profile.get result of the fixtures. */
export const PROFILE_GET: ProfileGetResult = {
  profile: PROFILE,
  validation: VALID,
};

/** A rejected reload result: the active version is unchanged. */
export const RELOAD_REJECTED: DefinitionReloadResult = {
  accepted: false,
  active: ACTIVE,
  validation: INVALID,
};

/** Return a successful outcome. */
export function ok<T>(result: T): Promise<InvokeOutcome<T>> {
  return Promise.resolve({ ok: true, result });
}

/** Return a failed outcome with `code`, `message`, and optional `data`. */
export function failed<T>(
  code: number,
  message: string,
  data?: unknown,
): Promise<InvokeOutcome<T>> {
  return Promise.resolve({ ok: false, error: { code, message, data } });
}

/** A settings port whose six calls are Jest mocks resolving to the fixtures. */
export interface FakeSettingsApi extends SettingsApi {
  readonly definitionStatus: jest.Mock<
    Promise<InvokeOutcome<DefinitionStatusResult>>,
    []
  >;
  readonly reloadDefinition: jest.Mock<
    Promise<InvokeOutcome<DefinitionReloadResult>>,
    []
  >;
  readonly definitionValidation: jest.Mock<
    Promise<InvokeOutcome<ValidationResultDocument>>,
    []
  >;
  readonly listVersions: jest.Mock<
    Promise<InvokeOutcome<{ readonly versions: readonly DefinitionVersion[] }>>,
    []
  >;
  readonly getProfile: jest.Mock<Promise<InvokeOutcome<ProfileGetResult>>, []>;
  readonly setProfile: jest.Mock<
    Promise<InvokeOutcome<{ readonly profile: FamilyProfileDocument }>>,
    [{ readonly profile: FamilyProfileDocument }]
  >;
}

/** Return a fake settings port resolving every call to the fixtures. */
export function fakeSettingsApi(): FakeSettingsApi {
  return {
    definitionStatus: jest.fn(() => ok(STATUS)),
    reloadDefinition: jest.fn(() =>
      ok<DefinitionReloadResult>({
        accepted: true,
        active: ACTIVE,
        validation: VALID,
      }),
    ),
    definitionValidation: jest.fn(() => ok(VALID)),
    listVersions: jest.fn(() => ok({ versions: [ACTIVE, OLDER] })),
    getProfile: jest.fn(() => ok(PROFILE_GET)),
    setProfile: jest.fn((params: { readonly profile: FamilyProfileDocument }) =>
      ok(params),
    ),
  };
}
