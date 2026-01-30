"""Power Flow Analyzer - Voltage Profile Chart"""

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend

import numpy as np
import pandas as pd
from typing import Optional, Tuple
from io import BytesIO

from ..models.network import NetworkModel


class VoltageProfileChart:
    """
    Generate voltage profile charts.
    """
    
    def __init__(self, network: NetworkModel):
        self._network = network
    
    def create_voltage_magnitude_chart(
        self,
        figsize: Tuple[int, int] = (10, 6),
        show_limits: bool = True
    ) -> plt.Figure:
        """
        Create voltage magnitude bar chart.
        
        Args:
            figsize: Figure size (width, height)
            show_limits: Whether to show voltage limit lines
            
        Returns:
            Matplotlib Figure object
        """
        results = self._network.results
        if results is None or not results.converged:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No results available', 
                   ha='center', va='center', fontsize=14)
            return fig
        
        bus_results = results.bus_results
        buses = self._network.get_all_buses()
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Data
        bus_indices = bus_results.index.tolist()
        voltages = bus_results['vm_pu'].values
        
        # Color based on voltage level
        colors = []
        for i, v in enumerate(voltages):
            v_min = buses.loc[bus_indices[i], 'min_vm_pu']
            v_max = buses.loc[bus_indices[i], 'max_vm_pu']
            
            if v < v_min:
                colors.append('#f38ba8')  # Red - undervoltage
            elif v > v_max:
                colors.append('#fab387')  # Orange - overvoltage
            else:
                colors.append('#a6e3a1')  # Green - normal
        
        # Create bar chart
        bars = ax.bar(range(len(bus_indices)), voltages, color=colors, edgecolor='white')
        
        # Add limit lines
        if show_limits:
            ax.axhline(y=1.0, color='#89b4fa', linestyle='--', linewidth=1, label='Nominal (1.0 pu)')
            ax.axhline(y=0.95, color='#f38ba8', linestyle=':', linewidth=1, label='Min (0.95 pu)')
            ax.axhline(y=1.05, color='#fab387', linestyle=':', linewidth=1, label='Max (1.05 pu)')
        
        # Labels
        ax.set_xlabel('Bus', fontsize=12)
        ax.set_ylabel('Voltage Magnitude (pu)', fontsize=12)
        ax.set_title('Voltage Profile', fontsize=14, fontweight='bold')
        ax.set_xticks(range(len(bus_indices)))
        ax.set_xticklabels([str(i) for i in bus_indices], rotation=45, ha='right')
        
        # Legend
        ax.legend(loc='upper right')
        
        # Grid
        ax.grid(True, axis='y', alpha=0.3)
        ax.set_axisbelow(True)
        
        # Y-axis limits
        ax.set_ylim(min(0.9, min(voltages) - 0.02), max(1.1, max(voltages) + 0.02))
        
        plt.tight_layout()
        return fig
    
    def create_voltage_angle_chart(
        self,
        figsize: Tuple[int, int] = (10, 6)
    ) -> plt.Figure:
        """
        Create voltage angle bar chart.
        
        Args:
            figsize: Figure size
            
        Returns:
            Matplotlib Figure object
        """
        results = self._network.results
        if results is None or not results.converged:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        bus_results = results.bus_results
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Data
        bus_indices = bus_results.index.tolist()
        angles = bus_results['va_degree'].values
        
        # Colors based on angle magnitude
        colors = ['#89b4fa' if a >= 0 else '#cba6f7' for a in angles]
        
        # Create bar chart
        ax.bar(range(len(bus_indices)), angles, color=colors, edgecolor='white')
        
        # Reference line
        ax.axhline(y=0, color='#cdd6f4', linestyle='-', linewidth=1)
        
        # Labels
        ax.set_xlabel('Bus', fontsize=12)
        ax.set_ylabel('Voltage Angle (degrees)', fontsize=12)
        ax.set_title('Voltage Angle Profile', fontsize=14, fontweight='bold')
        ax.set_xticks(range(len(bus_indices)))
        ax.set_xticklabels([str(i) for i in bus_indices], rotation=45, ha='right')
        
        # Grid
        ax.grid(True, axis='y', alpha=0.3)
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        return fig
    
    def save_chart(self, fig: plt.Figure, path: str, dpi: int = 150):
        """Save chart to file."""
        fig.savefig(path, dpi=dpi, bbox_inches='tight', 
                   facecolor='#1e1e2e', edgecolor='none')
        plt.close(fig)
    
    def get_chart_bytes(self, fig: plt.Figure, format: str = 'png') -> bytes:
        """Get chart as bytes for embedding."""
        buf = BytesIO()
        fig.savefig(buf, format=format, dpi=150, bbox_inches='tight',
                   facecolor='#1e1e2e', edgecolor='none')
        buf.seek(0)
        data = buf.getvalue()
        plt.close(fig)
        return data
