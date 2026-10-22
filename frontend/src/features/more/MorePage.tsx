import { List, ListRow } from "../../components/ListRow";
import { ScreenHeader } from "../../components/ScreenHeader";

/**
 * More: Goals, Review and Settings (SCREENS.md §2.5). Not separately designed; composed
 * from list rows and flagged for review (D-037).
 */
export function MorePage() {
  return (
    <>
      <ScreenHeader title="More" />
      <List label="More">
        <ListRow title="Goals" meta="Coming in a later phase" to="/goals" />
        <ListRow title="Review" meta="Coming in a later phase" to="/review" />
        <ListRow title="Settings" meta="Sync, appearance, your data" to="/settings" />
      </List>
    </>
  );
}
