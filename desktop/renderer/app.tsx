import type { JSX } from "react";

/** Properties of the application root component. */
export interface AppProps {
  /** The text of the page heading. */
  readonly title: string;
}

/**
 * The application root: a main landmark that holds the page heading.
 *
 * @param props The component properties.
 * @returns The rendered application root.
 */
export function App({ title }: AppProps): JSX.Element {
  return (
    <main>
      <h1>{title}</h1>
    </main>
  );
}
