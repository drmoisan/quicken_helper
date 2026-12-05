import type {
  FamilyProfileDocument,
  ProfileSetParams,
} from "../../shared/protocol/v1-methods";

/** The genders a child row may hold. */
export type ChildGender = "female" | "male" | "unspecified";

/** The gender choices in display order. */
export const CHILD_GENDERS: readonly ChildGender[] = [
  "female",
  "male",
  "unspecified",
];

/** One child row of the form; the birth date is `YYYY-MM-DD` text. */
export interface ChildRow {
  readonly label: string;
  readonly gender: ChildGender;
  readonly birthDate: string;
}

/** One celebration-date row of the form; month and day are text inputs. */
export interface CelebrationRow {
  readonly month: string;
  readonly day: string;
}

/** The editable family profile. */
export interface ProfileForm {
  readonly children: readonly ChildRow[];
  readonly celebrations: readonly CelebrationRow[];
}

const LABEL_PATTERN = /^child-[1-9][0-9]{0,2}$/;
const DATE_PATTERN = /^([0-9]{4})-([0-9]{2})-([0-9]{2})$/;
const NUMBER_PATTERN = /^[0-9]{1,2}$/;
const THIRTY_DAY_MONTHS: readonly number[] = [4, 6, 9, 11];

/** Return whether `year` is a Gregorian leap year. */
function isLeapYear(year: number): boolean {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

/** Return the days of `month`; February has 29 unless `year` is a common year. */
function daysIn(month: number, year?: number): number {
  if (month === 2) {
    return year === undefined || isLeapYear(year) ? 29 : 28;
  }
  return THIRTY_DAY_MONTHS.includes(month) ? 30 : 31;
}

/**
 * Return whether `month` and `day` form a valid month-day; February 29 is valid unless
 * `year` is given and is not a leap year.
 */
function isMonthDay(month: number, day: number, year?: number): boolean {
  return month >= 1 && month <= 12 && day >= 1 && day <= daysIn(month, year);
}

/** Return whether `text` is a `YYYY-MM-DD` calendar date. */
export function isCalendarDate(text: string): boolean {
  const match = DATE_PATTERN.exec(text);
  if (match === null) {
    return false;
  }
  return isMonthDay(Number(match[2]), Number(match[3]), Number(match[1]));
}

/**
 * Return the form of a stored profile.
 *
 * @param profile The stored profile.
 * @returns The editable rows.
 */
export function formFromProfile(profile: FamilyProfileDocument): ProfileForm {
  return {
    children: profile.children.map((child) => ({
      label: child.label,
      gender: child.gender,
      birthDate: child.birth_date,
    })),
    celebrations: profile.celebration_dates.map((date) => ({
      month: String(date.month),
      day: String(date.day),
    })),
  };
}

/** Return `form` with a new child row labelled after the existing rows. */
export function addChild(form: ProfileForm): ProfileForm {
  const label = `child-${String(form.children.length + 1)}`;
  return {
    ...form,
    children: [
      ...form.children,
      { label, gender: "unspecified", birthDate: "" },
    ],
  };
}

/** Return `form` without the child row at `index`. */
export function removeChild(form: ProfileForm, index: number): ProfileForm {
  return {
    ...form,
    children: form.children.filter((_, position) => position !== index),
  };
}

/** Return `form` with `change` applied to the child row at `index`. */
export function updateChild(
  form: ProfileForm,
  index: number,
  change: Partial<ChildRow>,
): ProfileForm {
  return {
    ...form,
    children: form.children.map((row, position) =>
      position === index ? { ...row, ...change } : row,
    ),
  };
}

/** Return `form` with a new empty celebration-date row. */
export function addCelebration(form: ProfileForm): ProfileForm {
  return {
    ...form,
    celebrations: [...form.celebrations, { month: "", day: "" }],
  };
}

/** Return `form` without the celebration-date row at `index`. */
export function removeCelebration(
  form: ProfileForm,
  index: number,
): ProfileForm {
  return {
    ...form,
    celebrations: form.celebrations.filter((_, position) => position !== index),
  };
}

/** Return `form` with `change` applied to the celebration-date row at `index`. */
export function updateCelebration(
  form: ProfileForm,
  index: number,
  change: Partial<CelebrationRow>,
): ProfileForm {
  return {
    ...form,
    celebrations: form.celebrations.map((row, position) =>
      position === index ? { ...row, ...change } : row,
    ),
  };
}

/** Return the client-check messages of one child row. */
function childErrors(row: ChildRow, index: number): string[] {
  const errors: string[] = [];
  if (!LABEL_PATTERN.test(row.label)) {
    errors.push(`children[${String(index)}].label must look like child-1.`);
  }
  if (!isCalendarDate(row.birthDate)) {
    errors.push(
      `children[${String(index)}].birth_date must be a YYYY-MM-DD date.`,
    );
  }
  return errors;
}

/** Return the client-check message of one celebration-date row, if any. */
function celebrationErrors(row: CelebrationRow, index: number): string[] {
  const valid =
    NUMBER_PATTERN.test(row.month) &&
    NUMBER_PATTERN.test(row.day) &&
    isMonthDay(Number(row.month), Number(row.day));
  return valid
    ? []
    : [
        `celebration_dates[${String(index)}] must be a month 1 to 12 and a valid day.`,
      ];
}

/**
 * Return every client-check failure of `form`; Save is enabled only when it is empty.
 *
 * @param form The form.
 * @returns The messages, each naming the failing path.
 */
export function formErrors(form: ProfileForm): readonly string[] {
  return [
    ...form.children.flatMap((row, index) => childErrors(row, index)),
    ...form.celebrations.flatMap((row, index) => celebrationErrors(row, index)),
  ];
}

/**
 * Return the `categories.profile.set` params of a form that passes the client checks.
 *
 * @param form The form.
 * @returns The params with numeric month and day.
 */
export function toProfileParams(form: ProfileForm): ProfileSetParams {
  return {
    profile: {
      schema_version: 1,
      children: form.children.map((row) => ({
        label: row.label,
        gender: row.gender,
        birth_date: row.birthDate,
      })),
      celebration_dates: form.celebrations.map((row) => ({
        month: Number(row.month),
        day: Number(row.day),
      })),
    },
  };
}
