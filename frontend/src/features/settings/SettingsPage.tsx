import { Panel } from "../../components/Panel";
import { ScreenHeader } from "../../components/ScreenHeader";
import { StatusPill } from "../../components/StatusPill";

/** Settings (SCREENS.md §14). TODO(P1-13): status rows, appearance, levels, export, name. */
export function SettingsPage() {
  return (
    <>
      <ScreenHeader title="Settings" />
      <Panel>
        <h2 className="type-title">Status</h2>
        <StatusPill className="mt-2" />
      </Panel>
    </>
  );
}
