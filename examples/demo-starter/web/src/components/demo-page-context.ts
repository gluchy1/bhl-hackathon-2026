import { createContext, useContext } from "react";

/** True inside the folded mobile sheet so RunAction renders its compact status strip. */
export const CompactActionContext = createContext(false);

export const useCompactAction = () => useContext(CompactActionContext);
