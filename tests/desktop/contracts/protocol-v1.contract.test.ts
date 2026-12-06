import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";

import Ajv2020 from "ajv/dist/2020";

import {
  MAIN_ONLY_METHODS,
  RENDERER_METHOD_ALLOWLIST,
} from "../../../desktop/shared/ipc/channels";
import { isJsonObject } from "../../../desktop/shared/protocol/json-rpc";
import {
  METHOD_NAMES,
  type DefinitionVersionActive,
  type FamilyProfileDocument,
  type MethodMap,
  type MethodName,
  type NotificationMap,
  type NotificationName,
  type OrdersMatchRow,
  type OrdersOrderSummary,
  type OrdersReviewRow,
  type SettingsDocument,
  type ValidationResultDocument,
} from "../../../desktop/shared/protocol/v1-methods";
import { orderSyncFixtures } from "./order-sync-fixtures";

import { categorizeMethodFixtures } from "./categorize-fixtures";
import { groceryMethodFixtures } from "./grocery-fixtures";
import { reviewMethodFixtures } from "./reviewFixtures";

// Contract tests pin the hand-written protocol types to the committed v1 schemas (D2).
// They read committed files only and write nothing.
const contractRoot = path.resolve(
  __dirname,
  "../../../contracts/sidecar-protocol/v1",
);
const baseUri = "https://quicken-helper.invalid/contracts/sidecar-protocol/v1/";

/**
 * Read and parse one committed JSON file under the contract root.
 *
 * @param relativePath The path relative to the contract root.
 * @returns The parsed JSON value.
 */
function readJson(relativePath: string): unknown {
  const parsed: unknown = JSON.parse(
    // eslint-disable-next-line security/detect-non-literal-fs-filename -- the path is built from the committed contract root and fixed names listed from it.
    readFileSync(path.join(contractRoot, relativePath), "utf8"),
  );
  return parsed;
}

/**
 * List the file names in one folder of the contract root.
 *
 * @param folder The folder relative to the contract root ("" for the root).
 * @returns The sorted file names.
 */
function listFiles(folder: string): string[] {
  // eslint-disable-next-line security/detect-non-literal-fs-filename -- the folder is a fixed subfolder of the committed contract root.
  return readdirSync(path.join(contractRoot, folder)).sort();
}

const schemaFiles = [
  ...listFiles("").filter((name) => name.endsWith(".schema.json")),
  ...listFiles("methods").map((name) => `methods/${name}`),
  ...listFiles("notifications").map((name) => `notifications/${name}`),
];

/**
 * Build one Ajv instance in strict mode that holds every v1 schema.
 *
 * `strict: true` keeps strictSchema, strictNumbers, and strictTuples on, so an unknown
 * keyword or format throws. The merged v1 schemas use union types and `properties` under
 * `allOf` without a sibling `type`, which the Ajv-specific lint options allowUnionTypes,
 * strictTypes, and strictRequired reject although the schemas are valid draft 2020-12.
 *
 * @returns The configured Ajv instance.
 */
function createAjv(): Ajv2020 {
  const ajv = new Ajv2020({
    strict: true,
    allowUnionTypes: true,
    strictTypes: false,
    strictRequired: false,
  });
  // Register every schema so cross-file references resolve by $id.
  for (const file of schemaFiles) {
    const schema = readJson(file);
    if (!isJsonObject(schema)) {
      throw new Error(`${file} is not a JSON object schema.`);
    }
    ajv.addSchema(schema);
  }
  return ajv;
}

/**
 * Validate `value` against the schema at `ref` and return the Ajv error text.
 *
 * @param ajv The Ajv instance.
 * @param ref The absolute schema reference.
 * @param value The message to validate.
 * @returns An empty string when valid, otherwise the error text.
 */
function validationErrors(ajv: Ajv2020, ref: string, value: unknown): string {
  const validate = ajv.getSchema(ref);
  if (validate === undefined) {
    return `no schema at ${ref}`;
  }
  return validate(value) ? "" : ajv.errorsText(validate.errors);
}

/**
 * Return the schema reference an example file validates against, by its file name.
 *
 * @param name The example file name.
 * @returns The absolute schema reference.
 */
function exampleSchemaRef(name: string): string {
  const stem = name.replace(/\.json$/, "");
  if (stem.startsWith("error.")) {
    return `${baseUri}envelope.schema.json#/$defs/error_response`;
  }
  if (stem === "task.progress.notification") {
    return `${baseUri}notifications/task.progress.schema.json`;
  }
  if (stem.startsWith("task.finished.")) {
    return `${baseUri}notifications/task.finished.schema.json`;
  }
  const kindStart = stem.lastIndexOf(".");
  return `${baseUri}methods/${stem.slice(0, kindStart)}.schema.json#/$defs/${stem.slice(kindStart + 1)}`;
}

const transaction = {
  index: 0,
  date: "2024-01-10",
  amount: "-30.00",
  payee: "Grocer Mart",
  memo: "",
  category: "Food",
  account: "Checking",
  checknum: "",
  cleared: "*",
  splits: [{ category: "Food", memo: "groceries", amount: "-30.00" }],
  split_count: 1,
  paired_index: null,
} as const;

const settingsDocument: SettingsDocument = {
  schema_version: 1,
  storage: {
    engine: "sqlite",
    sqlite_path: null,
    postgres: {
      host: "127.0.0.1",
      port: 55432,
      database: "quicken_helper",
      user: "quicken_helper",
      connect_timeout_seconds: 5,
    },
    database_id: null,
  },
  orders: { sync_start_date: "2025-01-01" },
  retailers: {
    amazon: { store_password: false },
    target: { store_password: false },
    walmart: { store_password: false },
  },
  categorization: {
    model: null,
    price_table: {
      "synthetic-model-1": {
        input: "8",
        cache_write_5m: "10",
        cache_write_1h: "16",
        cache_read: "0.20",
        output: "40",
      },
    },
    confidence_threshold: "0.7",
    items_per_request: 25,
    max_retries: 2,
    request_timeout_seconds: 300,
    max_tokens: 16000,
    effort: "high",
    cache_ttl: "5m",
  },
  splits: { mode: "per_category_tag" },
  grocery: {
    analysis_enabled: true,
    lists_path: null,
    overrides_path: null,
    price_sources: { bls: { enabled: true, area_code: "0000" } },
    price_cache_refresh_days: 7,
  },
};

// Synthetic orders payloads shared by the orders fixtures below.
const orderTarget = {
  retailer: "example-retailer",
  order_id: "SYN-ORDER-0001",
  target_kind: "charge",
  target_position: 0,
} as const;

const orderSummary: OrdersOrderSummary = {
  retailer: "example-retailer",
  order_id: "SYN-ORDER-0001",
  order_date: "2025-03-02",
  total: "40.00",
  item_count: 1,
  match_status: "matched",
  unverified_checks: ["charges_total"],
};

const orderMatch: OrdersMatchRow = {
  ...orderTarget,
  transaction_key: "ab".repeat(32),
  account: "Card",
  transaction_date: "2025-03-04",
  transaction_amount: "-40.00",
  status: "manual",
};

const orderReview: OrdersReviewRow = {
  ...orderTarget,
  target_kind: "refund",
  expected_amount: "40.00",
  reason: "ambiguous",
  candidate_keys: ["cd".repeat(32), "ef".repeat(32)],
};

const activeVersion: DefinitionVersionActive = {
  content_hash: "a".repeat(64),
  recorded_at: "2025-06-01T12:00:00+00:00",
  category_count: 82,
  group_count: 18,
  source: "history",
};

const validResult: ValidationResultDocument = { valid: true, issues: [] };

const familyProfile: FamilyProfileDocument = {
  schema_version: 1,
  children: [
    { label: "child-1", gender: "female", birth_date: "2016-03-14" },
    { label: "child-2", gender: "unspecified", birth_date: "2020-02-29" },
  ],
  celebration_dates: [{ month: 9, day: 10 }],
};

// One typed fixture per method: the compiler checks each against MethodMap, and the
// tests below check each against the method schema.
/** The methods that the probe view and grocery baseline feature adds. */
const ADDED_METHODS: readonly string[] = [
  "probe.run",
  "grocery.analysis.run",
  "grocery.report.get",
  "grocery.lists.get",
  "grocery.lists.correct",
  "grocery.overrides.status",
];

const methodFixtures: {
  readonly [M in MethodName]: {
    readonly params: MethodMap[M]["params"];
    readonly result: MethodMap[M]["result"];
  };
} = {
  "categories.definition.reload": {
    params: {},
    result: {
      accepted: false,
      active: activeVersion,
      validation: {
        valid: false,
        issues: [
          {
            code: "missing_date_rule_target",
            element_path: "/MECECategories",
            reason: "target category is missing",
          },
        ],
      },
    },
  },
  "categories.definition.status": {
    params: {},
    result: {
      active: activeVersion,
      working_copy_path:
        "C:/Users/user/AppData/Roaming/quicken_helper/categories-definition.xml",
      last_validation: validResult,
    },
  },
  "categories.definition.validation": { params: {}, result: validResult },
  "categories.profile.get": {
    params: {},
    result: { profile: familyProfile, validation: validResult },
  },
  "categories.profile.set": {
    params: { profile: familyProfile },
    result: { profile: familyProfile },
  },
  "categories.versions.list": {
    params: {},
    result: {
      versions: [
        {
          content_hash: "b".repeat(64),
          recorded_at: "2025-05-20T08:30:00.123456+00:00",
          category_count: 82,
          group_count: 18,
          source: "shipped_default",
        },
      ],
    },
  },
  ...categorizeMethodFixtures,
  ...reviewMethodFixtures,
  "convert.run": {
    params: {
      input_path: "in.qif",
      output_path: "out.csv",
      output_format: "csv",
      csv_profile: "quicken-windows",
      payee_queries: ["Grocer"],
      payee_match_mode: "contains",
      payee_combine: "any",
    },
    result: { task_id: "task-1" },
  },
  ...groceryMethodFixtures,
  "match.categories.list": {
    params: {},
    result: {
      qif: [{ index: 0, name: "Food", paired_index: 1 }],
      excel: [{ index: 1, name: "Groceries", paired_index: 0 }],
      pairs: [{ excel_index: 1, qif_index: 0 }],
    },
  },
  "match.categories.pair": {
    params: { excel_index: 1, qif_index: 0 },
    result: { pairs: [{ excel_index: 1, qif_index: 0 }] },
  },
  "match.categories.run": {
    params: { threshold: 0.8 },
    result: { task_id: "task-2" },
  },
  "match.categories.unpair": {
    params: { excel_index: 1 },
    result: { pairs: [] },
  },
  "match.transactions.list": {
    params: { include_reasons: true },
    result: {
      bank: [{ ...transaction, nonmatch_reason: "No Excel row" }],
      excel: [{ ...transaction, txn_id: "G-0001", rationale: "weekly" }],
      pairs: [{ bank_index: 0, excel_index: 0 }],
    },
  },
  "match.transactions.pair": {
    params: { bank_index: 0, excel_index: 0 },
    result: { pairs: [{ bank_index: 0, excel_index: 0 }] },
  },
  "match.transactions.run": {
    params: { min_score: 80 },
    result: { task_id: "task-3" },
  },
  "match.transactions.unpair": {
    params: { bank_index: 0 },
    result: { pairs: [] },
  },
  "orders.get": {
    params: { retailer: "example-retailer", order_id: "SYN-ORDER-0001" },
    result: {
      order: {
        ...orderSummary,
        subtotal: "40.00",
        tax: null,
        shipping: "0.00",
        fees: null,
        discounts: null,
        charges_complete: true,
        items: [
          {
            position: 0,
            description: "Synthetic widget",
            quantity: "1",
            unit_price: "40.00",
            line_total: "40.00",
            item_tax: null,
            returned: false,
          },
        ],
        charges: [{ position: 0, amount: "40.00", charge_date: null }],
        refunds: [
          {
            position: 0,
            item_position: 0,
            amount: "40.00",
            refund_date: "2025-03-10",
          },
        ],
        matches: [orderMatch],
        reviews: [orderReview],
      },
    },
  },
  "orders.list": {
    params: { match_status: "matched" },
    result: { orders: [orderSummary] },
  },
  "orders.match.list": {
    params: {},
    result: {
      matches: [orderMatch],
      reviews: [orderReview],
      candidates: [
        {
          transaction_key: "cd".repeat(32),
          account: "Checking",
          date: null,
          amount: "40.00",
          payee: "Synthetic Store",
        },
      ],
    },
  },
  "orders.match.pair": {
    params: { ...orderTarget, transaction_key: "ab".repeat(32) },
    result: { matches: [orderMatch] },
  },
  "orders.match.run": { params: {}, result: { task_id: "task-7" } },
  "orders.amazon.import": {
    params: { path: "data/amazon-export.zip" },
    result: { task_id: "task-8" },
  },
  "orders.match.unpair": { params: orderTarget, result: { matches: [] } },
  ...orderSyncFixtures,
  "probe.run": {
    params: {
      qdx_path: "in.qdx",
      data_model_path: "in.qif",
      out_path: "out/report.txt",
    },
    result: { task_id: "task-1" },
  },
  "session.load_excel": {
    params: { path: "book.xlsx" },
    result: { task_id: "task-4" },
  },
  "session.load_qif": {
    params: { path: "bank.qif", encoding: "utf-8" },
    result: { task_id: "task-5" },
  },
  "session.save": {
    params: {
      target: "merged_qif",
      output_path: "merged.qif",
      overwrite: true,
    },
    result: { task_id: "task-6" },
  },
  "settings.get": {
    params: {},
    result: { settings: settingsDocument, source: "defaults", errors: [] },
  },
  "settings.update": {
    params: {
      changes: {
        storage: { postgres: { port: 55433 } },
        retailers: { amazon: { store_password: true } },
      },
    },
    result: { settings: settingsDocument },
  },
  "storage.status": {
    params: { refresh: false },
    result: {
      engine: "sqlite",
      state: "ready",
      detail: null,
      schema_versions: [{ package: "quicken_helper.storage", version: 1 }],
      credential_store: "available",
    },
  },
  "system.handshake": {
    params: { protocol_version: "1.0", client_name: "quicken-helper-desktop" },
    result: {
      protocol_version: "1.0",
      sidecar_version: "0.1.0",
      methods: ["system.ping"],
    },
  },
  "system.ping": { params: {}, result: { status: "ok" } },
  "system.shutdown": { params: {}, result: { status: "shutting_down" } },
  "task.cancel": {
    params: { task_id: "task-1" },
    result: { task_id: "task-1", cancel_requested: true },
  },
};

// One typed fixture per notification, checked against NotificationMap and the schema.
const notificationFixtures: {
  readonly [N in NotificationName]: readonly NotificationMap[N][];
} = {
  "task.progress": [
    { task_id: "task-1", fraction: 0.5, message: "Reading" },
    { task_id: "task-1", fraction: null, message: "Starting" },
  ],
  "task.finished": [
    { task_id: "task-1", outcome: "succeeded", result: { pair_count: 1 } },
    {
      task_id: "task-2",
      outcome: "failed",
      error: { code: -32003, message: "io_error" },
    },
    {
      task_id: "task-3",
      outcome: "cancelled",
      error: { code: -32006, message: "task_cancelled" },
    },
  ],
};

describe("sidecar protocol v1 contract", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("compiles every schema in strict mode", () => {
    // Arrange
    const ajv = createAjv();
    const ids = schemaFiles.map((file) => `${baseUri}${file}`);

    // Act
    const compiled = ids.map((id) => ajv.getSchema(id) !== undefined);

    // Assert
    expect(schemaFiles.length).toBeGreaterThan(18);
    expect(compiled.every((ok) => ok)).toBe(true);
  });

  it("validates every example message", () => {
    // Arrange
    const ajv = createAjv();
    const examples = listFiles("examples");

    // Act
    const failures = examples
      .map((name) => ({
        name,
        errors: validationErrors(
          ajv,
          exampleSchemaRef(name),
          readJson(`examples/${name}`),
        ),
      }))
      .filter((entry) => entry.errors !== "");

    // Assert
    expect(examples.length).toBeGreaterThan(0);
    expect(failures).toEqual([]);
  });

  it("validates a typed fixture per method", () => {
    // Arrange
    const ajv = createAjv();

    // Act
    const failures = Object.entries(methodFixtures).flatMap(
      ([method, fixture]) => {
        const methodUri = `${baseUri}methods/${method}.schema.json#/$defs/`;
        const request = {
          jsonrpc: "2.0",
          id: 1,
          method,
          params: fixture.params,
        };
        const response = { jsonrpc: "2.0", id: 1, result: fixture.result };
        return [
          validationErrors(ajv, `${methodUri}request`, request),
          validationErrors(ajv, `${methodUri}response`, response),
        ]
          .filter((errors) => errors !== "")
          .map((errors) => `${method}: ${errors}`);
      },
    );

    // Assert
    expect(failures).toEqual([]);
    expect(Object.keys(methodFixtures).sort()).toEqual(
      [...METHOD_NAMES].sort(),
    );
  });

  it("validates a typed fixture per notification", () => {
    // Arrange
    const ajv = createAjv();
    const names: readonly NotificationName[] = [
      "task.finished",
      "task.progress",
    ];

    // Act
    const failures = Object.entries(notificationFixtures).flatMap(
      ([method, fixtures]) =>
        fixtures
          .map((params: unknown) =>
            validationErrors(
              ajv,
              `${baseUri}notifications/${method}.schema.json`,
              { jsonrpc: "2.0", method, params },
            ),
          )
          .filter((errors) => errors !== ""),
    );

    // Assert
    expect(failures).toEqual([]);
    expect(listFiles("notifications")).toEqual(
      names.map((name) => `${name}.schema.json`),
    );
  });

  it("method map keys equal the method schema files", () => {
    // Arrange
    const schemaMethods = listFiles("methods").map((name) =>
      name.replace(/\.schema\.json$/, ""),
    );

    // Act
    const methodMapKeys = [...METHOD_NAMES].sort();

    // Assert
    expect(methodMapKeys).toEqual(schemaMethods);
  });

  it("added methods are a subset of METHOD_NAMES", () => {
    // Arrange
    const names: readonly string[] = METHOD_NAMES;

    // Act
    const missing = ADDED_METHODS.filter((name) => !names.includes(name));

    // Assert
    expect(missing).toEqual([]);
    expect(ADDED_METHODS).toHaveLength(6);
    expect(ADDED_METHODS).toContain("probe.run");
  });

  it("renderer allowlist equals method map keys minus main-only methods", () => {
    // Arrange
    const expected = METHOD_NAMES.filter(
      (name) => !MAIN_ONLY_METHODS.has(name),
    ).sort();

    // Act
    const allowlist = [...RENDERER_METHOD_ALLOWLIST].sort();

    // Assert
    expect(allowlist).toEqual(expected);
    expect(allowlist).toHaveLength(METHOD_NAMES.length - 5);
    expect([...MAIN_ONLY_METHODS].sort()).toEqual([
      "orders.sync.login_secret",
      "orders.sync.submit",
      "system.handshake",
      "system.ping",
      "system.shutdown",
    ]);
  });

  it("session.save finished_result types transfers_skipped", () => {
    // Arrange
    const ajv = createAjv();
    const ref = `${baseUri}methods/session.save.schema.json#/$defs/finished_result`;
    const withValue = (value: unknown) => ({
      target: "merged_qif",
      output_path: "m.qif",
      transactions_written: 1,
      transfers_skipped: value,
    });

    // Act
    const valid = [0, null].map((value) =>
      validationErrors(ajv, ref, withValue(value)),
    );
    const invalid = [-1, "1"].map((value) =>
      validationErrors(ajv, ref, withValue(value)),
    );
    const missing = validationErrors(ajv, ref, {
      target: "merged_qif",
      output_path: "m.qif",
      transactions_written: 1,
    });

    // Assert
    expect(valid).toEqual(["", ""]);
    expect(invalid.every((errors) => errors !== "")).toBe(true);
    expect(missing).toContain("transfers_skipped");
  });
});
