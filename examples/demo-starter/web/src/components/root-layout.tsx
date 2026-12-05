import { HeadContent, Outlet } from "@tanstack/react-router";

/** Renders the matched page and the `<title>` set through its route's `head`. */
export function RootLayout() {
  return (
    <>
      <HeadContent />
      <Outlet />
    </>
  );
}
