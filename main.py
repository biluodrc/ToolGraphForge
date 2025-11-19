#!/usr/bin/env python3
"""
Bash Tool-Using Agentic 数据生成系统主程序
"""

import argparse
import yaml
import json
from pathlib import Path
from src.generator import DataGenerator


def load_config(config_path: str) -> dict:
    """加载配置文件"""
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config


def main():
    parser = argparse.ArgumentParser(
        description='Bash Tool-Using Agentic 数据生成系统'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='配置文件路径'
    )
    parser.add_argument(
        '--num-samples',
        type=int,
        default=None,
        help='生成样本数量（覆盖配置文件）'
    )
    parser.add_argument(
        '--rebuild-graph',
        action='store_true',
        help='强制重建工具图'
    )
    parser.add_argument(
        '--mode',
        type=str,
        choices=['real', 'simulate'],
        default=None,
        help='执行器模式（覆盖配置文件）'
    )
    parser.add_argument(
        '--test',
        type=str,
        default=None,
        help='测试模式：从单个指令生成样本'
    )
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config(args.config)
    
    # 覆盖配置
    if args.num_samples:
        config['num_samples'] = args.num_samples
    if args.mode:
        config['executor_mode'] = args.mode
    
    # 创建生成器
    generator = DataGenerator(config)
    
    try:
        if args.test:
            # 测试模式：从单个指令生成
            print(f"Testing with instruction: {args.test}")
            generator.initialize_components()
            sample = generator.generate_from_instruction(args.test)
            
            if sample:
                print("\n" + "="*50)
                print("Generated Sample:")
                print("="*50)
                print(json.dumps(sample, ensure_ascii=False, indent=2))
            else:
                print("Failed to generate sample")
        else:
            # 正常生成模式
            if args.rebuild_graph:
                generator.build_tool_graph(force_rebuild=True)
            
            samples = generator.generate_samples(
                num_samples=config['num_samples'],
                output_path=config.get('output_path', 'data/generated/samples.jsonl')
            )
            
            print(f"\n✅ 成功生成 {len(samples)} 个样本")
            print(f"📁 输出文件: {config.get('output_path', 'data/generated/samples.jsonl')}")
    
    finally:
        generator.cleanup()


if __name__ == '__main__':
    main()

