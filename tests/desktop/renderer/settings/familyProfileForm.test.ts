import {
  CHILD_GENDERS,
  addCelebration,
  addChild,
  formErrors,
  formFromProfile,
  isCalendarDate,
  removeCelebration,
  removeChild,
  toProfileParams,
  updateCelebration,
  updateChild,
  type ProfileForm,
} from "../../../../desktop/renderer/settings/familyProfileForm";
import { PROFILE } from "./settings-fixtures";

const EMPTY: ProfileForm = { children: [], celebrations: [] };

describe("isCalendarDate", () => {
  it.each([
    ["2016-03-14", true],
    ["2020-02-29", true],
    ["2000-02-29", true],
    ["2019-02-29", false],
    ["1900-02-29", false],
    ["2019-04-30", true],
    ["2019-04-31", false],
    ["2019-12-31", true],
    ["2019-13-01", false],
    ["2019-00-10", false],
    ["2019-01-00", false],
    ["2019-1-10", false],
    ["", false],
  ])("treats %s as %s", (text, expected) => {
    // Arrange / Act / Assert
    expect(isCalendarDate(text)).toBe(expected);
  });
});

describe("family profile form", () => {
  it("lists the three genders", () => {
    // Assert
    expect(CHILD_GENDERS).toEqual(["female", "male", "unspecified"]);
  });

  it("converts a stored profile to rows and back", () => {
    // Arrange / Act
    const form = formFromProfile(PROFILE);

    // Assert
    expect(form.children[1]).toEqual({
      label: "child-2",
      gender: "male",
      birthDate: "2019-12-28",
    });
    expect(form.celebrations).toEqual([{ month: "9", day: "10" }]);
    expect(formErrors(form)).toEqual([]);
    expect(toProfileParams(form)).toEqual({ profile: PROFILE });
  });

  it("adds and removes child rows", () => {
    // Arrange / Act
    const added = addChild(addChild(EMPTY));
    const removed = removeChild(added, 0);

    // Assert
    expect(added.children.map((row) => row.label)).toEqual([
      "child-1",
      "child-2",
    ]);
    expect(added.children[0]?.gender).toBe("unspecified");
    expect(removed.children.map((row) => row.label)).toEqual(["child-2"]);
  });

  it("updates one child row", () => {
    // Arrange
    const form = addChild(addChild(EMPTY));

    // Act
    const updated = updateChild(form, 1, {
      gender: "female",
      birthDate: "2018-07-04",
    });

    // Assert
    expect(updated.children[1]).toEqual({
      label: "child-2",
      gender: "female",
      birthDate: "2018-07-04",
    });
    expect(updated.children[0]).toBe(form.children[0]);
  });

  it("adds, updates, and removes celebration rows", () => {
    // Arrange
    const added = addCelebration(addCelebration(EMPTY));

    // Act
    const updated = updateCelebration(added, 0, { month: "2", day: "29" });
    const removed = removeCelebration(updated, 1);

    // Assert
    expect(added.celebrations).toEqual([
      { month: "", day: "" },
      { month: "", day: "" },
    ]);
    expect(updated.celebrations[1]).toBe(added.celebrations[1]);
    expect(removed.celebrations).toEqual([{ month: "2", day: "29" }]);
  });

  it("reports the label and date checks with the failing path", () => {
    // Arrange
    const form: ProfileForm = {
      children: [
        { label: "first", gender: "male", birthDate: "2016-03-14" },
        { label: "child-2", gender: "male", birthDate: "03/14/2016" },
      ],
      celebrations: [],
    };

    // Act
    const errors = formErrors(form);

    // Assert
    expect(errors).toEqual([
      "children[0].label must look like child-1.",
      "children[1].birth_date must be a YYYY-MM-DD date.",
    ]);
  });

  it.each([
    [{ month: "", day: "10" }, false],
    [{ month: "9", day: "x" }, false],
    [{ month: "13", day: "1" }, false],
    [{ month: "2", day: "29" }, true],
    [{ month: "2", day: "30" }, false],
    [{ month: "11", day: "31" }, false],
    [{ month: "12", day: "31" }, true],
  ])("checks the celebration row %j (valid %s)", (row, valid) => {
    // Arrange
    const form: ProfileForm = { children: [], celebrations: [row] };

    // Act
    const errors = formErrors(form);

    // Assert
    expect(errors).toEqual(
      valid
        ? []
        : ["celebration_dates[0] must be a month 1 to 12 and a valid day."],
    );
  });

  it("converts month and day text to numbers", () => {
    // Arrange
    const form: ProfileForm = {
      children: [],
      celebrations: [{ month: "02", day: "09" }],
    };

    // Act
    const params = toProfileParams(form);

    // Assert
    expect(params.profile.celebration_dates).toEqual([{ month: 2, day: 9 }]);
    expect(params.profile.schema_version).toBe(1);
  });
});
