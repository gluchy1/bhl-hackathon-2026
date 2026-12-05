import { Link } from "@tanstack/react-router";
import { ArrowRight, FlaskConical } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useDemos, type Demo } from "@/lib/demos";
import { cn } from "@/lib/utils";

/** Landing page listing every registered demo automatically from the router tree. */
export function DemoHome() {
  const demos = useDemos();
  return (
    <div className="dark min-h-dvh w-full bg-background text-foreground">
      <main className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8 md:py-14">
        <header className="flex flex-col gap-2">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <FlaskConical className="size-4 text-sky-400" />
            BHL 2026 · Demo Workbench
          </div>
          <h1 className="font-heading text-2xl font-semibold md:text-3xl">Pick a demo</h1>
          <p className="max-w-2xl text-muted-foreground">
            Prototype and compare multiple hackathon ideas in one app. Every route that declares{" "}
            <code className="rounded bg-muted px-1 py-0.5 text-xs">staticData.demo</code> appears
            here and in the switcher automatically.
          </p>
        </header>

        <ul className="grid gap-4 md:grid-cols-2">
          {demos.map((demo) => (
            <li key={demo.to} className="flex">
              <DemoCard demo={demo} />
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}

function DemoCard({ demo }: { demo: Demo }) {
  return (
    <Card className="w-full">
      <CardHeader className="gap-1.5">
        <div className="flex items-center gap-2">
          <demo.icon className={cn("size-5", demo.accent)} />
          <CardTitle className="text-lg">
            <h2>{demo.label}</h2>
          </CardTitle>
        </div>
        <CardDescription>{demo.description}</CardDescription>
      </CardHeader>

      <CardContent className="flex flex-1 flex-col gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {demo.tags.map((tag) => (
            <Badge key={tag} variant="secondary">
              {tag}
            </Badge>
          ))}
        </div>
      </CardContent>

      <CardFooter className="mt-auto border-t">
        <Link to={demo.to} className={cn(buttonVariants(), "w-full sm:w-auto")}>
          Open {demo.label}
          <ArrowRight data-icon="inline-end" />
        </Link>
      </CardFooter>
    </Card>
  );
}
