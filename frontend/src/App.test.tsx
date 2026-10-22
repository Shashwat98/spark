import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";

import App from "./App.tsx";

describe("App", () => {
  it("renders the placeholder shell", () => {
    const html = renderToString(<App />);

    expect(html).toContain("Spark");
    expect(html).toContain("Checking the laptop…");
  });
});
