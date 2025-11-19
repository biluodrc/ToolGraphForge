"""
主数据生成流程模块
整合所有组件，实现完整的数据生成流程
"""

import json
import jsonlines
from pathlib import Path
from typing import List, Dict, Any, Optional
from tqdm import tqdm

from .data_loader import DataLoader
from .tool_graph import ToolGraph
from .random_walk import RandomWalkGenerator
from .executor import BashExecutor
from .qa_synthesizer import QASynthesizer


class DataGenerator:
    """数据生成器主类"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: 配置字典
        """
        self.config = config
        self.data_loader = DataLoader(config.get('data_dir', 'data/raw'))
        self.tool_graph = None
        self.random_walk_gen = None
        self.executor = None
        self.qa_synthesizer = QASynthesizer()
        
    def build_tool_graph(self, force_rebuild: bool = False) -> ToolGraph:
        """
        构建工具图
        
        Args:
            force_rebuild: 是否强制重建（即使已有保存的图）
        """
        graph_path = self.config.get('tool_graph_path', 'data/generated/tool_graph.json')
        
        # 如果已存在且不强制重建，直接加载
        if not force_rebuild and Path(graph_path).exists():
            print(f"Loading existing tool graph from {graph_path}")
            self.tool_graph = ToolGraph(
                alpha=self.config.get('alpha', 1.0),
                beta=self.config.get('beta', 0.2)
            )
            self.tool_graph.load(graph_path)
            return self.tool_graph
        
        # 构建新图
        print("Building tool graph...")
        self.tool_graph = ToolGraph(
            alpha=self.config.get('alpha', 1.0),
            beta=self.config.get('beta', 0.2)
        )
        
        # 加载数据
        data = self.data_loader.load_all(self.config.get('datasets', {}))
        
        # 从traces构建
        if data['traces']:
            self.tool_graph.build_from_traces(data['traces'])
        
        # 从原始语料库构建
        if data['raw_corpus']:
            self.tool_graph.build_from_raw_corpus(
                data['raw_corpus'],
                window_size=self.config.get('cooccurrence_window', 10)
            )
        
        # 最终化图
        self.tool_graph.finalize_graph()
        
        # 保存
        Path(graph_path).parent.mkdir(parents=True, exist_ok=True)
        self.tool_graph.save(graph_path)
        
        return self.tool_graph
    
    def initialize_components(self):
        """初始化所有组件"""
        # 构建工具图
        self.build_tool_graph()
        
        # 初始化随机游走生成器
        self.random_walk_gen = RandomWalkGenerator(
            tool_graph=self.tool_graph,
            max_depth=self.config.get('max_depth', 5),
            max_paths=self.config.get('max_paths', 3)
        )
        
        # 初始化执行器
        executor_mode = self.config.get('executor_mode', 'simulate')
        self.executor = BashExecutor(
            mode=executor_mode,
            sandbox_dir=self.config.get('sandbox_dir')
        )
    
    def generate_samples(self, num_samples: int, 
                        output_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        生成指定数量的样本
        
        Args:
            num_samples: 要生成的样本数量
            output_path: 输出文件路径（可选）
            
        Returns:
            生成的样本列表
        """
        if self.tool_graph is None:
            self.initialize_components()
        
        samples = []
        output_path = output_path or self.config.get('output_path', 'data/generated/samples.jsonl')
        
        print(f"Generating {num_samples} samples...")
        
        # 加载原始指令（如果有）
        original_instructions = []
        data = self.data_loader.load_all(self.config.get('datasets', {}))
        for trace in data['traces']:
            if trace.get('instruction'):
                original_instructions.append(trace['instruction'])
        
        for i in tqdm(range(num_samples)):
            try:
                # 选择生成方式
                use_instruction = (len(original_instructions) > 0 and 
                                 i % 3 == 0)  # 30%使用原始指令
                
                if use_instruction:
                    # 基于指令生成
                    instruction = original_instructions[i % len(original_instructions)]
                    action_tree = self.random_walk_gen.generate_from_instruction(instruction)
                else:
                    # 随机生成
                    action_tree = self.random_walk_gen.generate_action_tree(
                        branching_prob=self.config.get('branching_prob', 0.3)
                    )
                
                if not action_tree.paths:
                    continue
                
                # 执行Action Tree
                execution_data = self.executor.execute_action_tree(action_tree)
                
                # 合成QA
                sample = self.qa_synthesizer.synthesize_sample(action_tree, execution_data)
                
                if sample:
                    # 如果使用了原始指令，添加到样本中
                    if use_instruction:
                        sample['original_instruction'] = instruction
                        sample['question'] = self.qa_synthesizer.enhance_question_with_context(
                            sample['question'], instruction
                        )
                    
                    samples.append(sample)
                    
            except Exception as e:
                print(f"Error generating sample {i}: {e}")
                continue
        
        # 保存样本
        if samples:
            self._save_samples(samples, output_path)
            print(f"Generated {len(samples)} samples, saved to {output_path}")
        
        return samples
    
    def _save_samples(self, samples: List[Dict[str, Any]], output_path: str):
        """保存样本到文件"""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        if output_path.endswith('.jsonl'):
            with jsonlines.open(output_path, mode='w') as writer:
                for sample in samples:
                    writer.write(sample)
        else:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(samples, f, ensure_ascii=False, indent=2)
    
    def generate_from_instruction(self, instruction: str) -> Dict[str, Any]:
        """
        从单个指令生成样本（用于测试）
        """
        if self.tool_graph is None:
            self.initialize_components()
        
        # 生成Action Tree
        action_tree = self.random_walk_gen.generate_from_instruction(instruction)
        
        if not action_tree.paths:
            return None
        
        # 执行
        execution_data = self.executor.execute_action_tree(action_tree)
        
        # 合成QA
        sample = self.qa_synthesizer.synthesize_sample(action_tree, execution_data)
        
        if sample:
            sample['original_instruction'] = instruction
            sample['question'] = self.qa_synthesizer.enhance_question_with_context(
                sample['question'], instruction
            )
        
        return sample
    
    def cleanup(self):
        """清理资源"""
        if self.executor:
            self.executor.cleanup()

