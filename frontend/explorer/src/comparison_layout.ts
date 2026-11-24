import {Orientation, type SerializedDockview} from 'dockview-react';

type GroupNode = SerializedDockview['grid']['root'];

export function comparisonLayout({grid, panels}: SerializedDockview): SerializedDockview {
  const left = ['reading', ...(panels.molecular ? ['molecular'] : [])];
  const orientation = panels.orientation ?? {id: 'orientation', contentComponent: 'orientation', title: 'Context'};
  function column(views: string[]): GroupNode {
    const activeView = views[0];
    return {type: 'leaf', size: grid.width / 2, data: {id: `compare-${activeView}`, views, activeView}};
  }
  return {
    panels: {...panels, orientation},
    grid: {...grid, orientation: Orientation.HORIZONTAL, root: {
      type: 'branch', size: grid.height, data: [column(left), column(['reference', 'orientation'])],
    }},
    activeGroup: 'compare-reading',
  };
}
