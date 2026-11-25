/** Preserve the supplied numeric value instead of rounding it to one decimal. */
export const formatSourceNumber = (value: number): string =>
  value.toLocaleString("en-US", {maximumSignificantDigits: 21});

/** Conservative type sizing for the dedicated editorial heading band. */
export const headlineFontSize = (text: string): number =>
  text.length > 80 ? 48 : text.length > 54 ? 56 : 64;
