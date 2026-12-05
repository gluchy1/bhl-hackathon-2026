import { Link } from "@tanstack/react-router";
import { Check, ChevronsUpDown, LayoutGrid } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useCurrentDemo, useDemos } from "@/lib/demos";
import { cn } from "@/lib/utils";

/** Top-right switcher showing the active demo and linking to every other demo + home. */
export function DemoSwitcher({ className }: { className?: string }) {
  const demos = useDemos();
  const current = useCurrentDemo();
  const CurrentIcon = current?.icon ?? LayoutGrid;

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        render={
          <Button
            variant="outline"
            aria-label={`Demo: ${current?.label ?? "none"}. Switch demo`}
            className={cn(
              "h-9 max-w-[calc(100vw-1.5rem)] gap-2 bg-background/85! pr-2 pl-2.5 backdrop-blur-md",
              className,
            )}
          />
        }
      >
        <CurrentIcon className={cn("size-4", current?.accent)} />
        <span className="truncate font-medium">{current?.label ?? "Demos"}</span>
        <ChevronsUpDown className="text-muted-foreground" />
      </DropdownMenuTrigger>

      <DropdownMenuContent align="end" className="dark w-80 max-w-[calc(100vw-1.5rem)]">
        <DropdownMenuGroup>
          <DropdownMenuLabel>Switch demo</DropdownMenuLabel>
          {demos.map((demo) => (
            <DropdownMenuItem
              key={demo.to}
              render={<Link to={demo.to} />}
              className="items-start gap-2.5 py-2"
            >
              <demo.icon className={cn("mt-0.5", demo.accent)} />
              <span className="flex min-w-0 flex-1 flex-col gap-0.5">
                <span className="font-medium">{demo.label}</span>
                <span className="text-xs text-muted-foreground">{demo.description}</span>
              </span>
              {demo.to === current?.to && <Check className="mt-0.5" aria-label="Current demo" />}
            </DropdownMenuItem>
          ))}
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem render={<Link to="/" />} className="py-2">
          <LayoutGrid />
          All demos
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
