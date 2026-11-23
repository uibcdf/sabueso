import type {SerializedDockview} from 'dockview-react';

type Node = SerializedDockview['grid']['root'];
type Group = Exclude<Node['data'], Node[]>;
type FloatingGroup = NonNullable<SerializedDockview['floatingGroups']>[number];

/** Save the primary layout without touching the live Dockview instance. */
export function withoutReference(layout: SerializedDockview): SerializedDockview {
  if (!layout.panels.reference) return layout;

  const groups = new Set<string>();
  function projectGroup(group: Group): Group | undefined {
    const views = group.views.filter(view => view !== 'reference');
    if (!views.length) return undefined;
    groups.add(group.id);
    const activeView = group.activeView === 'reference' ? views[0] : group.activeView;
    return {...group, views, activeView};
  }
  function projectNode(node: Node): Node | undefined {
    if (Array.isArray(node.data)) {
      const data = node.data.map(projectNode).filter(child => child !== undefined);
      return data.length ? {...node, data} : undefined;
    }
    const data = projectGroup(node.data);
    return data ? {...node, data} : undefined;
  }

  const grid = layout.grid;
  const root = projectNode(grid.root) ?? {...grid.root, data: []};
  const floatingGroups = layout.floatingGroups?.flatMap<FloatingGroup>(group => {
    if (group.grid) {
      const root = projectNode(group.grid.root);
      return root ? [{...group, grid: {...group.grid, root}}] : [];
    }
    const data = group.data && projectGroup(group.data);
    return data ? [{...group, data}] : [];
  });
  const panels = {...layout.panels};
  delete panels.reference;
  const activeGroup = layout.activeGroup && groups.has(layout.activeGroup)
    ? layout.activeGroup : undefined;
  return {...layout, grid: {...grid, root}, panels, floatingGroups, activeGroup};
}
