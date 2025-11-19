"""
随机游走生成调用链模块
在工具图上执行随机游走，生成单路径或多路径Action Tree
"""

import random
from typing import List, Dict, Any, Optional, Set
from collections import defaultdict


class ActionTree:
    """Action Tree类，表示多路径的工具调用树"""
    
    def __init__(self, root: str):
        self.root = root
        self.paths = []  # List[List[str]]: 多条路径
        self.tree_structure = {}  # 树形结构表示
        
    def add_path(self, path: List[str]):
        """添加一条路径"""
        if path and path[0] == self.root:
            self.paths.append(path)
        elif path:
            # 如果路径不以root开始，添加root
            self.paths.append([self.root] + path)
    
    def build_tree_structure(self):
        """构建树形结构"""
        self.tree_structure = {self.root: {}}
        
        for path in self.paths:
            current = self.tree_structure[self.root]
            for i, tool in enumerate(path[1:], 1):
                if tool not in current:
                    current[tool] = {}
                current = current[tool]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'root': self.root,
            'paths': self.paths,
            'num_paths': len(self.paths),
            'max_depth': max(len(p) for p in self.paths) if self.paths else 0
        }


class RandomWalkGenerator:
    """随机游走生成器"""
    
    def __init__(self, tool_graph, max_depth: int = 5, max_paths: int = 3):
        """
        Args:
            tool_graph: ToolGraph实例
            max_depth: 最大深度
            max_paths: 最大路径数（用于多路径树）
        """
        self.tool_graph = tool_graph
        self.max_depth = max_depth
        self.max_paths = max_paths
    
    def generate_single_path(self, root: Optional[str] = None) -> List[str]:
        """
        生成单条路径
        
        Args:
            root: 起始工具，如果为None则随机选择
            
        Returns:
            工具序列
        """
        if root is None:
            # 从流行工具中随机选择
            popular_tools = self.tool_graph.get_popular_tools(top_k=50)
            if not popular_tools:
                return []
            root = random.choice(popular_tools)
        
        path = [root]
        current = root
        visited = {root}  # 避免循环
        
        for _ in range(self.max_depth - 1):
            next_tool = self.tool_graph.get_weighted_sample(current)
            
            if next_tool is None:
                break
            
            # 避免重复访问（可选，也可以允许）
            if next_tool in visited:
                # 有一定概率继续，避免过早终止
                if random.random() < 0.3:
                    break
                else:
                    continue
            
            path.append(next_tool)
            visited.add(next_tool)
            current = next_tool
        
        return path
    
    def generate_action_tree(self, root: Optional[str] = None, 
                           branching_prob: float = 0.3) -> ActionTree:
        """
        生成多路径Action Tree
        
        Args:
            root: 起始工具
            branching_prob: 分支概率（在某个节点分叉的概率）
            
        Returns:
            ActionTree实例
        """
        if root is None:
            popular_tools = self.tool_graph.get_popular_tools(top_k=50)
            if not popular_tools:
                return ActionTree("")
            root = random.choice(popular_tools)
        
        tree = ActionTree(root)
        
        # 生成多条路径
        for _ in range(self.max_paths):
            path = self._generate_path_with_branching(root, branching_prob)
            if path:
                tree.add_path(path)
        
        # 去重路径
        unique_paths = []
        seen = set()
        for path in tree.paths:
            path_tuple = tuple(path)
            if path_tuple not in seen:
                unique_paths.append(path)
                seen.add(path_tuple)
        tree.paths = unique_paths
        
        tree.build_tree_structure()
        return tree
    
    def _generate_path_with_branching(self, root: str, branching_prob: float) -> List[str]:
        """
        生成带分支的路径
        """
        path = [root]
        current = root
        visited = {root}
        
        for depth in range(self.max_depth - 1):
            neighbors = self.tool_graph.get_neighbors(current)
            
            if not neighbors:
                break
            
            # 根据分支概率决定是否分叉
            if depth > 0 and random.random() < branching_prob and len(neighbors) > 1:
                # 分叉：选择不同的邻居
                available = [t for t, _ in neighbors if t not in visited]
                if available:
                    next_tool = random.choice(available)
                else:
                    # 如果都访问过，按权重选择
                    tools, weights = zip(*neighbors)
                    next_tool = random.choices(tools, weights=weights, k=1)[0]
            else:
                # 正常按权重选择
                next_tool = self.tool_graph.get_weighted_sample(current)
            
            if next_tool is None:
                break
            
            # 避免重复访问
            if next_tool in visited and random.random() < 0.5:
                break
            
            path.append(next_tool)
            visited.add(next_tool)
            current = next_tool
        
        return path
    
    def generate_from_instruction(self, instruction: str, 
                                  tool_keywords: Dict[str, List[str]] = None) -> ActionTree:
        """
        根据指令生成Action Tree
        通过关键词匹配选择合适的root工具
        
        Args:
            instruction: 任务指令
            tool_keywords: 工具关键词映射，例如 {'grep': ['search', 'find', 'match']}
        """
        if tool_keywords is None:
            tool_keywords = self._default_tool_keywords()
        
        instruction_lower = instruction.lower()
        
        # 匹配关键词找到合适的root
        root = None
        best_match_score = 0
        
        for tool, keywords in tool_keywords.items():
            score = sum(1 for kw in keywords if kw in instruction_lower)
            if score > best_match_score:
                best_match_score = score
                root = tool
        
        # 如果没匹配到，使用随机root
        if root is None:
            popular_tools = self.tool_graph.get_popular_tools(top_k=20)
            root = random.choice(popular_tools) if popular_tools else None
        
        if root is None:
            return ActionTree("")
        
        return self.generate_action_tree(root=root)
    
    def _default_tool_keywords(self) -> Dict[str, List[str]]:
        """默认工具关键词映射"""
        return {
            'grep': ['search', 'find', 'match', 'grep', 'filter', 'contain'],
            'find': ['find', 'locate', 'search', 'file'],
            'ls': ['list', 'show', 'display', 'directory'],
            'cd': ['change', 'directory', 'navigate', 'go'],
            'cat': ['read', 'display', 'show', 'content', 'file'],
            'sed': ['replace', 'substitute', 'edit', 'modify'],
            'awk': ['process', 'parse', 'extract', 'column'],
            'sort': ['sort', 'order', 'arrange'],
            'wc': ['count', 'lines', 'words', 'characters'],
            'python': ['python', 'script', 'run', 'execute'],
            'pytest': ['test', 'pytest', 'testing'],
            'pip': ['install', 'package', 'pip'],
            'make': ['build', 'compile', 'make'],
            'gcc': ['compile', 'build', 'gcc', 'c']
        }

