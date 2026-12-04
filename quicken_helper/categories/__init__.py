"""Category definition, family profile, and date-rule engine of the desktop helper.

The package loads and validates the user-editable category definition, keeps a
version history of accepted definitions, stores the local family profile, and
decides birthday and Christmas categories from purchase dates. The names below
are the public interfaces of spec "Public Interfaces"; downstream children
import them from ``quicken_helper.categories``.
"""

from quicken_helper.categories.binding import CategoryServices, open_category_services
from quicken_helper.categories.content_hash import compute_content_hash
from quicken_helper.categories.date_rules import (
    CategoryDecision,
    DateRuleOutcome,
    ItemAttributes,
    NoDecision,
    ReviewFlag,
    ReviewReason,
    evaluate_date_rules,
)
from quicken_helper.categories.file_store import TextFileStore
from quicken_helper.categories.model import (
    BIRTHDAY_CATEGORY,
    CHRISTMAS_CATEGORY,
    Category,
    CategoryDefinition,
    CategoryGroup,
)
from quicken_helper.categories.parser import serialize_definition
from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    Gender,
    LlmChild,
    MonthDay,
    ProfileParseResult,
    age_at,
    project_for_llm,
    validate_profile,
)
from quicken_helper.categories.profile_store import FamilyProfileStore
from quicken_helper.categories.validator import (
    DefinitionLoadResult,
    ValidationIssue,
    ValidationResult,
    load_definition,
)
from quicken_helper.categories.version_repository import (
    CATEGORY_MIGRATIONS,
    CategoryMigration,
    CategoryVersionRepository,
    upgrade,
)
from quicken_helper.categories.versions import CategoryVersionStore, VersionRecord
from quicken_helper.categories.working_copy import (
    ActiveDefinition,
    CategoryConfiguration,
    DefinitionIOError,
    DefinitionSource,
    ReloadOutcome,
)

__all__ = [
    "BIRTHDAY_CATEGORY",
    "CATEGORY_MIGRATIONS",
    "CHRISTMAS_CATEGORY",
    "ActiveDefinition",
    "Category",
    "CategoryConfiguration",
    "CategoryDecision",
    "CategoryDefinition",
    "CategoryGroup",
    "CategoryMigration",
    "CategoryServices",
    "CategoryVersionRepository",
    "CategoryVersionStore",
    "ChildProfile",
    "DateRuleOutcome",
    "DefinitionIOError",
    "DefinitionLoadResult",
    "DefinitionSource",
    "FamilyProfile",
    "FamilyProfileStore",
    "Gender",
    "ItemAttributes",
    "LlmChild",
    "MonthDay",
    "NoDecision",
    "ProfileParseResult",
    "ReloadOutcome",
    "ReviewFlag",
    "ReviewReason",
    "TextFileStore",
    "ValidationIssue",
    "ValidationResult",
    "VersionRecord",
    "age_at",
    "compute_content_hash",
    "evaluate_date_rules",
    "load_definition",
    "open_category_services",
    "project_for_llm",
    "serialize_definition",
    "upgrade",
    "validate_profile",
]
