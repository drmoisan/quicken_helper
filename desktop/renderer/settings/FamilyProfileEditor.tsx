import { useState, type JSX } from "react";

import type {
  FamilyProfileDocument,
  ProfileSetParams,
} from "../../shared/protocol/v1-methods";
import {
  addCelebration,
  addChild,
  CHILD_GENDERS,
  formErrors,
  formFromProfile,
  removeCelebration,
  removeChild,
  toProfileParams,
  updateCelebration,
  updateChild,
  type ChildGender,
  type ProfileForm,
} from "./familyProfileForm";

/** Properties of the family profile editor. */
export interface FamilyProfileEditorProps {
  /** The stored profile the form starts from. */
  readonly profile: FamilyProfileDocument;
  /** True while a request is in flight; disables Save. */
  readonly busy: boolean;
  /** Called with the converted params when the user clicks Save. */
  readonly onSave: (params: ProfileSetParams) => void;
}

/** Return the gender a select value names, or `unspecified` for any other text. */
function toGender(value: string): ChildGender {
  return CHILD_GENDERS.find((gender) => gender === value) ?? "unspecified";
}

/**
 * Edit the child rows and celebration-date rows of the family profile. Save stays
 * disabled while a client check fails.
 *
 * @param props The component properties.
 * @returns The editor.
 */
export function FamilyProfileEditor({
  profile,
  busy,
  onSave,
}: FamilyProfileEditorProps): JSX.Element {
  const [form, setForm] = useState<ProfileForm>(() => formFromProfile(profile));
  const errors = formErrors(form);
  return (
    <section aria-labelledby="settings-profile-heading">
      <h3 id="settings-profile-heading">Family profile</h3>
      {form.children.map((child, index) => {
        const name = `child ${String(index + 1)}`;
        return (
          <fieldset key={`child-${String(index)}`}>
            <legend>{`Child ${String(index + 1)}`}</legend>
            <input
              aria-label={`Label of ${name}`}
              value={child.label}
              onChange={(event) => {
                setForm(
                  updateChild(form, index, { label: event.target.value }),
                );
              }}
            />
            <select
              aria-label={`Gender of ${name}`}
              value={child.gender}
              onChange={(event) => {
                setForm(
                  updateChild(form, index, {
                    gender: toGender(event.target.value),
                  }),
                );
              }}
            >
              {CHILD_GENDERS.map((gender) => (
                <option key={gender} value={gender}>
                  {gender}
                </option>
              ))}
            </select>
            <input
              aria-label={`Birth date of ${name}`}
              placeholder="YYYY-MM-DD"
              value={child.birthDate}
              onChange={(event) => {
                setForm(
                  updateChild(form, index, { birthDate: event.target.value }),
                );
              }}
            />
            <button
              type="button"
              onClick={() => {
                setForm(removeChild(form, index));
              }}
            >
              {`Remove ${name}`}
            </button>
          </fieldset>
        );
      })}
      <button
        type="button"
        onClick={() => {
          setForm(addChild(form));
        }}
      >
        Add child
      </button>
      {form.celebrations.map((row, index) => {
        const name = `celebration date ${String(index + 1)}`;
        return (
          <fieldset key={`celebration-${String(index)}`}>
            <legend>{`Celebration date ${String(index + 1)}`}</legend>
            <input
              aria-label={`Month of ${name}`}
              value={row.month}
              onChange={(event) => {
                setForm(
                  updateCelebration(form, index, { month: event.target.value }),
                );
              }}
            />
            <input
              aria-label={`Day of ${name}`}
              value={row.day}
              onChange={(event) => {
                setForm(
                  updateCelebration(form, index, { day: event.target.value }),
                );
              }}
            />
            <button
              type="button"
              onClick={() => {
                setForm(removeCelebration(form, index));
              }}
            >
              {`Remove ${name}`}
            </button>
          </fieldset>
        );
      })}
      <button
        type="button"
        onClick={() => {
          setForm(addCelebration(form));
        }}
      >
        Add celebration date
      </button>
      {errors.length === 0 ? null : (
        <ul aria-label="Profile checks">
          {errors.map((error) => (
            <li key={error}>{error}</li>
          ))}
        </ul>
      )}
      <button
        type="button"
        disabled={busy || errors.length > 0}
        onClick={() => {
          onSave(toProfileParams(form));
        }}
      >
        Save profile
      </button>
    </section>
  );
}
