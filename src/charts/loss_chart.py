"""Power Flow Analyzer - Loss Chart"""

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

import numpy as np
from typing import Tuple
from io import BytesIO

from ..models.network import NetworkModel


class LossChart:
    """
    Generate loss distribution charts.
    """
    
    def __init__(self, network: NetworkModel):
        self._network = network
    
    def create_loss_pie_chart(
        self,
        figsize: Tuple[int, int] = (8, 8)
    ) -> plt.Figure:
        """
        Create loss distribution pie chart.
        
        Returns:
            Matplotlib Figure object
        """
        results = self._network.results
        if results is None or not results.converged:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        # Calculate losses by component type
        net = self._network.net
        
        line_loss = 0.0
        trafo_loss = 0.0
        
        if hasattr(net, 'res_line') and len(net.res_line) > 0:
            line_loss = net.res_line['pl_mw'].sum()
        
        if hasattr(net, 'res_trafo') and len(net.res_trafo) > 0:
            trafo_loss = net.res_trafo['pl_mw'].sum()
        
        total_loss = line_loss + trafo_loss
        
        if total_loss <= 0:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No losses to display',
                   ha='center', va='center', fontsize=14)
            return fig
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Data
        labels = []
        sizes = []
        colors = ['#89b4fa', '#f9e2af']
        explode = []
        
        if line_loss > 0:
            labels.append(f'Line Losses\n{line_loss:.2f} MW')
            sizes.append(line_loss)
            explode.append(0.02)
        
        if trafo_loss > 0:
            labels.append(f'Transformer Losses\n{trafo_loss:.2f} MW')
            sizes.append(trafo_loss)
            explode.append(0.02)
        
        # Create pie chart
        wedges, texts, autotexts = ax.pie(
            sizes, 
            labels=labels,
            colors=colors[:len(sizes)],
            explode=explode,
            autopct='%1.1f%%',
            startangle=90,
            textprops={'color': '#cdd6f4', 'fontsize': 11}
        )
        
        # Style autotexts
        for autotext in autotexts:
            autotext.set_color('#1e1e2e')
            autotext.set_fontweight('bold')
        
        # Title
        ax.set_title(f'Total Losses: {total_loss:.2f} MW', 
                    fontsize=14, fontweight='bold', color='#cdd6f4')
        
        plt.tight_layout()
        return fig
    
    def create_loss_breakdown_chart(
        self,
        figsize: Tuple[int, int] = (12, 6),
        top_n: int = 10
    ) -> plt.Figure:
        """
        Create loss breakdown by line chart.
        
        Args:
            figsize: Figure size
            top_n: Show top N lines with highest losses
            
        Returns:
            Matplotlib Figure object
        """
        results = self._network.results
        if results is None or not results.converged:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        line_results = results.line_results
        if line_results is None or len(line_results) == 0:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No line results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        lines = self._network.get_all_lines()
        
        # Create loss data
        loss_data = []
        for idx in line_results.index:
            from_bus = lines.loc[idx, 'from_bus']
            to_bus = lines.loc[idx, 'to_bus']
            loss = line_results.loc[idx, 'pl_mw']
            loss_data.append({
                'line': f"{from_bus}-{to_bus}",
                'loss': loss
            })
        
        import pandas as pd
        loss_df = pd.DataFrame(loss_data)
        loss_df = loss_df.sort_values('loss', ascending=True).tail(top_n)
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Create horizontal bar chart
        y_pos = range(len(loss_df))
        ax.barh(y_pos, loss_df['loss'], color='#f38ba8', edgecolor='white')
        
        # Labels
        ax.set_xlabel('Active Power Loss (MW)', fontsize=12)
        ax.set_ylabel('Line', fontsize=12)
        ax.set_title(f'Top {top_n} Lines by Losses', fontsize=14, fontweight='bold')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(loss_df['line'])
        
        # Add value labels
        for i, loss in enumerate(loss_df['loss']):
            ax.text(loss + 0.01, i, f'{loss:.3f} MW', 
                   va='center', fontsize=9, color='#cdd6f4')
        
        # Grid
        ax.grid(True, axis='x', alpha=0.3)
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        return fig
    
    def save_chart(self, fig: plt.Figure, path: str, dpi: int = 150):
        """Save chart to file."""
        fig.savefig(path, dpi=dpi, bbox_inches='tight',
                   facecolor='#1e1e2e', edgecolor='none')
        plt.close(fig)
