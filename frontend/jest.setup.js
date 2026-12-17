import "@testing-library/jest-dom";
import { TextEncoder } from "node:util";

// React Router needs TextEncoder. Browsers have it, but Jest's fake one does not.
global.TextEncoder = TextEncoder;
global.scrollTo = () => {};
