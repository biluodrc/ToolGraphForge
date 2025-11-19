"""
工具图构建模块
从数据集中提取工具节点和边，构建有向图
"""

import networkx as nx
from typing import List, Dict, Any, Set, Tuple
from collections import defaultdict, Counter
import json


class ToolGraph:
    """工具图类，用于构建和管理工具调用关系图"""
    
    # 工具层级定义
    TOOL_LAYERS = {
        'filesystem': ['ls', 'cd', 'tree', 'pwd', 'find', 'mkdir', 'rm', 'cp', 'mv', 'cat', 'head', 'tail'],
        'text_processing': ['grep', 'sed', 'awk', 'cut', 'uniq', 'sort', 'wc', 'tr', 'diff', 'patch'],
        'execution': ['python', 'pip', 'gcc', 'make', 'pytest', 'node', 'npm', 'bash', 'sh', 'curl', 'wget'],
        'system': ['chmod', 'chown', 'sudo', 'kill', 'ps', 'top', 'df', 'du', 'tar', 'zip', 'unzip']
    }
    
    def __init__(self, alpha: float = 1.0, beta: float = 0.2):
        """
        Args:
            alpha: 强边（transition）的权重系数
            beta: 弱边（co-occurrence）的权重系数
        """
        self.graph = nx.DiGraph()
        self.alpha = alpha
        self.beta = beta
        self.transition_counts = defaultdict(int)  # (tool1, tool2) -> count
        self.cooccurrence_counts = defaultdict(int)  # (tool1, tool2) -> count
        self.tool_frequencies = Counter()
        self.tool_to_layer = {}
        
        # 初始化层级映射
        for layer, tools in self.TOOL_LAYERS.items():
            for tool in tools:
                self.tool_to_layer[tool] = layer
    
    def normalize_tool_name(self, tool: str) -> str:
        """
        标准化工具名称
        例如: "grep -R ." -> "grep"
        """
        if not tool:
            return None
        
        tool = tool.strip().lower()
        
        # 移除路径前缀
        tool = tool.split('/')[-1]
        
        # 移除常见后缀
        tool = tool.split('.')[0]
        
        # 移除常见前缀
        if tool.startswith('sudo '):
            tool = tool[5:]
        tool = tool.split()[0] if tool.split() else tool
        
        return tool if tool else None
    
    def add_transition(self, tool1: str, tool2: str, weight: int = 1):
        """
        添加工具转换边（强边）
        来自真实的命令序列
        """
        tool1 = self.normalize_tool_name(tool1)
        tool2 = self.normalize_tool_name(tool2)
        
        if tool1 and tool2 and tool1 != tool2:
            self.transition_counts[(tool1, tool2)] += weight
            self.tool_frequencies[tool1] += 1
            self.tool_frequencies[tool2] += 1
    
    def add_cooccurrence(self, tools: List[str], weight: int = 1):
        """
        添加共现边（弱边）
        来自同一脚本/文件中的工具
        """
        tools = [self.normalize_tool_name(t) for t in tools if self.normalize_tool_name(t)]
        tools = list(set(tools))  # 去重
        
        for i, tool1 in enumerate(tools):
            for tool2 in tools[i+1:]:
                if tool1 != tool2:
                    # 双向共现
                    self.cooccurrence_counts[(tool1, tool2)] += weight
                    self.cooccurrence_counts[(tool2, tool1)] += weight
    
    def build_from_traces(self, traces: List[Dict[str, Any]]):
        """
        从trace数据构建工具图
        """
        print("Building tool graph from traces...")
        
        for trace in traces:
            commands = trace.get('commands', [])
            if isinstance(commands, str):
                commands = [commands]
            
            # 提取工具序列
            tool_sequence = []
            for cmd in commands:
                tool = self.normalize_tool_name(cmd)
                if tool:
                    tool_sequence.append(tool)
            
            # 添加转换边（强边）
            for i in range(len(tool_sequence) - 1):
                self.add_transition(tool_sequence[i], tool_sequence[i+1])
            
            # 添加共现边（弱边）
            if len(tool_sequence) > 1:
                self.add_cooccurrence(tool_sequence)
        
        print(f"Processed {len(traces)} traces")
    
    def build_from_raw_corpus(self, raw_commands: List[str], window_size: int = 10):
        """
        从原始语料库构建共现边
        使用滑动窗口提取共现关系
        """
        print("Building tool graph from raw corpus...")
        
        all_tools = []
        for cmd in raw_commands:
            tool = self.normalize_tool_name(cmd)
            if tool:
                all_tools.append(tool)
        
        # 滑动窗口提取共现
        for i in range(len(all_tools) - window_size + 1):
            window = all_tools[i:i+window_size]
            unique_tools = list(set(window))
            if len(unique_tools) > 1:
                self.add_cooccurrence(unique_tools, weight=1)
        
        print(f"Processed {len(raw_commands)} raw commands")
    
    def finalize_graph(self):
        """
        最终化图：计算边权重并构建NetworkX图
        """
        print("Finalizing tool graph...")
        
        # 计算所有边的权重
        all_edges = set(self.transition_counts.keys()) | set(self.cooccurrence_counts.keys())
        
        for (tool1, tool2) in all_edges:
            transition_weight = self.transition_counts.get((tool1, tool2), 0)
            cooccurrence_weight = self.cooccurrence_counts.get((tool1, tool2), 0)
            
            final_weight = self.alpha * transition_weight + self.beta * cooccurrence_weight
            
            if final_weight > 0:
                self.graph.add_edge(tool1, tool2, weight=final_weight)
        
        # 添加所有节点（即使没有边）
        all_tools = set(self.tool_frequencies.keys())
        for tool in all_tools:
            if tool not in self.graph:
                self.graph.add_node(tool)
        
        print(f"Graph finalized: {self.graph.number_of_nodes()} nodes, {self.graph.number_of_edges()} edges")
    
    def get_tool_layer(self, tool: str) -> str:
        """获取工具所属层级"""
        tool = self.normalize_tool_name(tool)
        return self.tool_to_layer.get(tool, 'other')
    
    def get_popular_tools(self, top_k: int = 50) -> List[str]:
        """获取最流行的工具"""
        return [tool for tool, _ in self.tool_frequencies.most_common(top_k)]
    
    def get_neighbors(self, tool: str) -> List[Tuple[str, float]]:
        """
        获取工具的后继节点（带权重）
        返回: [(tool, weight), ...]
        """
        tool = self.normalize_tool_name(tool)
        if tool not in self.graph:
            return []
        
        neighbors = []
        for successor in self.graph.successors(tool):
            weight = self.graph[tool][successor].get('weight', 0.0)
            neighbors.append((successor, weight))
        
        return neighbors
    
    def get_weighted_sample(self, tool: str) -> str:
        """
        根据权重采样下一个工具
        返回: 下一个工具名称
        """
        neighbors = self.get_neighbors(tool)
        if not neighbors:
            return None
        
        tools, weights = zip(*neighbors)
        weights = list(weights)
        
        # 归一化权重
        total_weight = sum(weights)
        if total_weight == 0:
            return None
        
        import random
        return random.choices(tools, weights=weights, k=1)[0]
    
    def save(self, filepath: str):
        """保存工具图到文件"""
        data = {
            'nodes': list(self.graph.nodes()),
            'edges': [(u, v, d) for u, v, d in self.graph.edges(data=True)],
            'tool_frequencies': dict(self.tool_frequencies),
            'tool_layers': self.tool_to_layer,
            'alpha': self.alpha,
            'beta': self.beta
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"Tool graph saved to {filepath}")
    
    def load(self, filepath: str):
        """从文件加载工具图"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        self.graph = nx.DiGraph()
        self.graph.add_nodes_from(data['nodes'])
        self.graph.add_edges_from([(u, v, d) for u, v, d in data['edges']])
        
        self.tool_frequencies = Counter(data['tool_frequencies'])
        self.tool_to_layer = data.get('tool_layers', {})
        self.alpha = data.get('alpha', 1.0)
        self.beta = data.get('beta', 0.2)
        
        print(f"Tool graph loaded from {filepath}")

