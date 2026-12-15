import { useEffect, useState } from "react";
import MashupApp from "@/mashup/MashupApp";
import Showcase from "@/showcase/Showcase";

/** Tiny hash router: the mashup app at "#/", the design system at "#/design-system". */
export default function App() {
  const [hash, setHash] = useState(() => window.location.hash);
  useEffect(() => {
    const onChange = () => setHash(window.location.hash);
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return hash === "#/design-system" ? <Showcase /> : <MashupApp />;
}
