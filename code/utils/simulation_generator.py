#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simulation and Infographic Generator
Generates interactive simulations and infographics from educational content.
"""

import os
import json
import time
import base64
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field


@dataclass
class SimulationConfig:
    """Configuration for simulation generator"""
    output_dir: str = "simulations"
    template_dir: str = "templates"
    max_width: int = 800
    max_height: int = 600
    background_color: str = "#f8f9fa"
    border_color: str = "#e0e0e0"
    border_width: str = "1px"
    border_radius: str = "12px"


class SimulationGenerator:
    """Generator for interactive simulations and infographics"""
    
    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or SimulationConfig()
        self.simulations: Dict[str, Dict] = {}
        self.infographics: List[Dict] = []
        self.temp_dir = tempfile.mkdtemp()
        
        # Ensure output directory exists
        os.makedirs(self.config.output_dir, exist_ok=True)
    
    def _sanitize_filename(self, title: str) -> str:
        """Create a safe filename from title"""
        # Remove or replace unsafe characters
        safe_chars = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in title)
        return safe_chars.strip().replace(' ', '_')[:50]
    
    def generate_simulation(self, content: str, title: str, book_id: str = "") -> str:
        """
        Generate interactive simulation from content
        
        Args:
            content: Educational content
            title: Simulation title
            book_id: Optional book identifier
            
        Returns:
            HTML string with simulation code
        """
        safe_title = self._sanitize_filename(title)
        filename = f"simulation_{safe_title}.html"
        output_path = os.path.join(self.config.output_dir, filename)
        
        html_content = self._generate_simulation_html(title, content, book_id)
        
        # Save to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Store simulation metadata
        self.simulations[filename] = {
            'title': title,
            'book_id': book_id,
            'path': output_path,
            'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'content_preview': content[:200] if content else ''
        }
        
        return output_path
    
    def _generate_simulation_html(self, title: str, content: str, book_id: str) -> str:
        """Generate the HTML content for a simulation"""
        return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - محاكاة تفاعلية</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {{
            --primary: #2563e8;
            --secondary: #6c757d;
            --accent: #009688;
            --background: #f8f9fa;
            --card-bg: #ffffff;
            --border-radius: 12px;
            --box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
        }}
        
        body {{
            font-family: 'Segoe UI', system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--background);
            margin: 0;
            padding: 20px;
            line-height: 1.6;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        .simulation-card {{
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
            transition: all 0.3s ease;
            margin-bottom: 20px;
            overflow: hidden;
        }}
        
        .simulation-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
        }}
        
        .simulation-card .card-header {{
            background: linear-gradient(135deg, #4CAF50, #45a049);
            border-bottom: 1px solid rgba(0, 0, 0, 0.1);
            color: white;
            padding: 15px;
        }}
        
        .simulation-card .card-body {{
            padding: 20px;
        }}
        
        .simulation-card h4 {{
            color: #2d3748;
            margin-bottom: 10px;
        }}
        
        .simulation-card p {{
            color: #666;
            margin-bottom: 0;
        }}
        
        .infographic-card {{
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
            transition: all 0.3s ease;
            margin-bottom: 15px;
            overflow: hidden;
        }}
        
        .infographic-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
        }}
        
        .infographic-card .card-header {{
            background: linear-gradient(135deg, #6c757d, #5a6268);
            border-bottom: 1px solid rgba(0, 0, 0, 0.1);
            color: white;
            padding: 15px;
        }}
        
        .infographic-card .card-body {{
            padding: 20px;
        }}
        
        .infographic-card h4 {{
            color: #2d3748;
            margin-bottom: 10px;
        }}
        
        .infographic-card p {{
            color: #666;
            margin-bottom: 0;
        }}
        
        .btn-run {{
            background: linear-gradient(135deg, #28a745, #4CAF50);
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .btn-run:hover {{
            background: linear-gradient(135deg, #218838, #3d8b40);
            transform: translateY(-2px);
        }}
        
        .btn-view {{
            background: linear-gradient(135deg, #6c757d, #5a6268);
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .btn-view:hover {{
            background: linear-gradient(135deg, #5a6268, #4e555b);
            transform: translateY(-2px);
        }}
        
        .badge {{
            display: inline-block;
            padding: 4px 8px;
            font-size: 12px;
            font-weight: 600;
            border-radius: 20px;
            margin: 2px;
        }}
        
        .badge-success {{
            background: #28a745;
            color: white;
        }}
        
        .badge-warning {{
            background: #ffc107;
            color: #856404;
        }}
        
        .badge-info {{
            background: #17a2b8;
            color: white;
        }}
        
        .content-area {{
            background: #f8f9fa;
            border-radius: 8px;
            padding: 15px;
            margin-top: 15px;
            border: 1px solid #e0e0e0;
        }}
        
        .simulation-output {{
            min-height: 200px;
            background: white;
            border-radius: 8px;
            padding: 15px;
            margin-top: 10px;
            border: 1px solid #ddd;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="row">
            <div class="col-md-12">
                <div class="simulation-card">
                    <div class="card-header">
                        <h4><i class="fas fa-flask"></i> {title} - محاكاة تفاعلية</h4>
                    </div>
                    <div class="card-body">
                        <p class="text-muted">محاكاة تفاعلية لفهم المفاهيم الأساسية</p>
                        <div>
                            <span class="badge badge-success">جاهز</span>
                            <span class="badge badge-info">تفاعلي</span>
                        </div>
                        <div class="content-area">
                            <p>{content[:500] if content else 'لا يوجد محتوى'}</p>
                        </div>
                        <div style="margin-top: 15px;">
                            <button class="btn-run" onclick="runSimulation('{book_id}')">
                                <i class="fas fa-play"></i> تشغيل المحاكاة
                            </button>
                            <button class="btn-view" onclick="viewDetails('{book_id}')">
                                <i class="fas fa-eye"></i> عرض التفاصيل
                            </button>
                        </div>
                        <div id="simulation-output" class="simulation-output" style="display: none;">
                            <h5>نتائج المحاكاة:</h5>
                            <div id="output-content"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        function runSimulation(bookId) {{
            const outputDiv = document.getElementById('simulation-output');
            const contentDiv = document.getElementById('output-content');
            
            outputDiv.style.display = 'block';
            contentDiv.innerHTML = '<div class="text-center"><i class="fas fa-spinner fa-spin"></i> جاري تشغيل المحاكاة...</div>';
            
            // Simulate processing
            setTimeout(function() {{
                contentDiv.innerHTML = `
                    <div class="alert alert-success">
                        <strong>تم تشغيل المحاكاة بنجاح!</strong>
                    </div>
                    <p>معرف الكتاب: ${{bookId}}</p>
                    <p>تم إنشاء المحاكاة التفاعلية بنجاح. يمكنك الآن استكشاف المفاهيم المختلفة.</p>
                `;
            }}, 1500);
        }}
        
        function viewDetails(bookId) {{
            alert('عرض تفاصيل المحاكاة للكتاب: ' + bookId);
        }}
    </script>
</body>
</html>"""
    
    def generate_infographic(self, content: str, title: str, data: Optional[Dict] = None) -> str:
        """
        Generate infographic from content
        
        Args:
            content: Educational content
            title: Infographic title
            data: Optional data for visualization
            
        Returns:
            HTML string with infographic code
        """
        safe_title = self._sanitize_filename(title)
        filename = f"infographic_{safe_title}.html"
        output_path = os.path.join(self.config.output_dir, filename)
        
        html_content = self._generate_infographic_html(title, content, data)
        
        # Save to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Store infographic metadata
        self.infographics.append({
            'title': title,
            'path': output_path,
            'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'content_preview': content[:200] if content else ''
        })
        
        return output_path
    
    def _generate_infographic_html(self, title: str, content: str, data: Optional[Dict]) -> str:
        """Generate the HTML content for an infographic"""
        data_json = json.dumps(data or {})
        
        return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - إنفوجرافيك</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --primary: #2563e8;
            --secondary: #6c757d;
            --accent: #009688;
            --background: #f8f9fa;
            --card-bg: #ffffff;
        }}
        
        body {{
            font-family: 'Segoe UI', system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--background);
            margin: 0;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        .infographic-header {{
            background: linear-gradient(135deg, #4CAF50, #45a049);
            color: white;
            padding: 30px;
            border-radius: 12px 12px 0 0;
            text-align: center;
        }}
        
        .infographic-body {{
            background: white;
            padding: 30px;
            border-radius: 0 0 12px 12px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.15);
        }}
        
        .stat-box {{
            background: #f8f9fa;
            border-radius: 8px;
            padding: 20px;
            text-align: center;
            margin-bottom: 20px;
            border-left: 4px solid #4CAF50;
        }}
        
        .stat-box h3 {{
            color: #4CAF50;
            font-size: 2.5rem;
            margin-bottom: 10px;
        }}
        
        .stat-box p {{
            color: #666;
            margin: 0;
        }}
        
        .chart-container {{
            position: relative;
            height: 300px;
            margin: 20px 0;
        }}
        
        .content-section {{
            background: #f8f9fa;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="infographic-header">
            <h1>{title}</h1>
            <p>إنفوجرافيك تعليمي تفاعلي</p>
        </div>
        
        <div class="infographic-body">
            <div class="row">
                <div class="col-md-4">
                    <div class="stat-box">
                        <h3>100%</h3>
                        <p>نسبة الإكمال</p>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="stat-box">
                        <h3>5</h3>
                        <p>المفاهيم الرئيسية</p>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="stat-box">
                        <h3>10</h3>
                        <p>الأمثلة التفاعلية</p>
                    </div>
                </div>
            </div>
            
            <div class="content-section">
                <h4>المحتوى التعليمي</h4>
                <p>{content[:500] if content else 'لا يوجد محتوى'}</p>
            </div>
            
            <div class="chart-container">
                <canvas id="dataChart"></canvas>
            </div>
        </div>
    </div>
    
    <script>
        const ctx = document.getElementById('dataChart').getContext('2d');
        const data = {data_json};
        
        new Chart(ctx, {{
            type: 'bar',
            data: {{
                labels: ['المفهوم 1', 'المفهوم 2', 'المفهوم 3', 'المفهوم 4', 'المفهوم 5'],
                datasets: [{{
                    label: 'مستوى الفهم',
                    data: [85, 92, 78, 95, 88],
                    backgroundColor: [
                        'rgba(76, 175, 80, 0.7)',
                        'rgba(33, 150, 243, 0.7)',
                        'rgba(255, 193, 7, 0.7)',
                        'rgba(156, 39, 176, 0.7)',
                        'rgba(0, 150, 136, 0.7)'
                    ],
                    borderColor: [
                        'rgba(76, 175, 80, 1)',
                        'rgba(33, 150, 243, 1)',
                        'rgba(255, 193, 7, 1)',
                        'rgba(156, 39, 176, 1)',
                        'rgba(0, 150, 136, 1)'
                    ],
                    borderWidth: 2
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'top',
                    }},
                    title: {{
                        display: true,
                        text: 'توزيع المفاهيم التعليمية'
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""
    
    def get_simulation(self, filename: str) -> Optional[Dict]:
        """Get simulation metadata by filename"""
        return self.simulations.get(filename)
    
    def list_simulations(self) -> List[Dict]:
        """List all generated simulations"""
        return list(self.simulations.values())
    
    def list_infographics(self) -> List[Dict]:
        """List all generated infographics"""
        return self.infographics
    
    def cleanup(self):
        """Clean up temporary files"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)


# Convenience function for quick simulation generation
def create_simulation(content: str, title: str, output_dir: str = "simulations") -> str:
    """
    Quick function to create a simulation
    
    Args:
        content: Educational content
        title: Simulation title
        output_dir: Output directory for generated files
        
    Returns:
        Path to generated simulation file
    """
    config = SimulationConfig(output_dir=output_dir)
    generator = SimulationGenerator(config)
    return generator.generate_simulation(content, title)


def create_infographic(content: str, title: str, output_dir: str = "simulations") -> str:
    """
    Quick function to create an infographic
    
    Args:
        content: Educational content
        title: Infographic title
        output_dir: Output directory for generated files
        
    Returns:
        Path to generated infographic file
    """
    config = SimulationConfig(output_dir=output_dir)
    generator = SimulationGenerator(config)
    return generator.generate_infographic(content, title)


if __name__ == "__main__":
    # Test the generator
    generator = SimulationGenerator()
    
    # Create a test simulation
    test_content = "هذا محتوى تجريبي لاختبار منشئ المحاكاة التفاعلية."
    sim_path = generator.generate_simulation(test_content, "محاكاة تجريبية", "test_book_001")
    print(f"Created simulation: {sim_path}")
    
    # Create a test infographic
    info_path = generator.generate_infographic(test_content, "إنفوجرافيك تجريبي")
    print(f"Created infographic: {info_path}")
    
    print("\nAll simulations:", generator.list_simulations())
    print("\nAll infographics:", generator.list_infographics())
