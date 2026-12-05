import {
  Link,
  SearchParamError,
  useRouter,
  type ErrorComponentProps,
} from "@tanstack/react-router";
import type { ReactNode } from "react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { apiErrorMessage } from "@/lib/api-error";

export function RouteError({ error, reset }: ErrorComponentProps) {
  const router = useRouter();
  return (
    <Fallback title="Something went wrong" description={describe(error)}>
      <Button
        onClick={() => {
          reset();
          void router.invalidate();
        }}
      >
        Try again
      </Button>
      <Link to="/" className={buttonVariants({ variant: "outline" })}>
        All demos
      </Link>
    </Fallback>
  );
}

export function NotFound() {
  return (
    <Fallback title="Page not found" description="There is nothing at this address.">
      <Link to="/" className={buttonVariants()}>
        All demos
      </Link>
    </Fallback>
  );
}

function Fallback(props: { title: string; description: string; children: ReactNode }) {
  return (
    <div className="dark flex h-dvh w-full items-center justify-center bg-background p-4 text-foreground">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle className="text-lg">{props.title}</CardTitle>
          <CardDescription>{props.description}</CardDescription>
        </CardHeader>
        <CardContent className="flex gap-2">{props.children}</CardContent>
      </Card>
    </div>
  );
}

const describe = (error: unknown) =>
  error instanceof SearchParamError
    ? "This link's parameters are invalid or out of date."
    : apiErrorMessage(error);
