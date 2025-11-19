#!/usr/bin/env python3
"""
自动下载数据集脚本
从HuggingFace和GitHub自动下载所需的数据集
"""

import os
import json
import jsonlines
from pathlib import Path
from datasets import load_dataset
from huggingface_hub import hf_hub_download
import requests
import subprocess
from tqdm import tqdm


class DatasetDownloader:
    """数据集下载器"""
    
    def __init__(self, base_dir: str = "data/raw"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    def download_huggingface_dataset(self, dataset_name: str, 
                                   output_dir: str,
                                   split: str = None,
                                   streaming: bool = False,
                                   data_files: str = None):
        """从HuggingFace下载数据集"""
        output_path = self.base_dir / output_dir
        output_path.mkdir(parents=True, exist_ok=True)
        
        print(f"📥 下载 {dataset_name} 到 {output_path}...")
        
        try:
            # 构建load_dataset参数
            load_kwargs = {}
            if data_files:
                load_kwargs['data_files'] = data_files
            if streaming:
                load_kwargs['streaming'] = True
            
            if streaming:
                # 流式下载
                dataset = load_dataset(dataset_name, **load_kwargs)
                if split:
                    dataset = dataset[split]
                elif isinstance(dataset, dict):
                    # 如果有多个split，取第一个
                    dataset = list(dataset.values())[0]
                
                # 保存为JSONL
                output_file = output_path / f"{split or 'data'}.jsonl"
                with jsonlines.open(output_file, mode='w') as writer:
                    for item in tqdm(dataset, desc=f"下载 {dataset_name}"):
                        writer.write(item)
            else:
                # 普通下载
                dataset = load_dataset(dataset_name, **load_kwargs)
                if split:
                    dataset = dataset[split]
                
                # 保存数据集
                if isinstance(dataset, dict):
                    # 多个split
                    for split_name, split_data in dataset.items():
                        output_file = output_path / f"{split_name}.jsonl"
                        split_data.to_json(output_file, force_ascii=False)
                        print(f"  ✅ 保存 {split_name} 到 {output_file}")
                else:
                    # 单个split
                    output_file = output_path / "data.jsonl"
                    dataset.to_json(output_file, force_ascii=False)
                    print(f"  ✅ 保存到 {output_file}")
            
            print(f"  ✅ {dataset_name} 下载完成")
            return True
            
        except Exception as e:
            print(f"  ❌ 下载 {dataset_name} 失败: {e}")
            return False
    
    def download_huggingface_file(self, repo_id: str, filename: str, 
                                 output_dir: str, subfolder: str = None):
        """从HuggingFace下载单个文件"""
        output_path = self.base_dir / output_dir
        output_path.mkdir(parents=True, exist_ok=True)
        
        print(f"📥 下载 {repo_id}/{filename} 到 {output_path}...")
        
        try:
            local_file = hf_hub_download(
                repo_id=repo_id,
                filename=filename,
                local_dir=output_path,
                local_dir_use_symlinks=False,
                subfolder=subfolder
            )
            print(f"  ✅ 下载完成: {local_file}")
            return True
        except Exception as e:
            print(f"  ❌ 下载失败: {e}")
            return False
    
    def download_github_repo(self, repo_url: str, output_dir: str, 
                           subfolder: str = None):
        """从GitHub下载仓库或子目录"""
        output_path = self.base_dir / output_dir
        output_path.mkdir(parents=True, exist_ok=True)
        
        print(f"📥 克隆 {repo_url} 到 {output_path}...")
        
        try:
            # 使用git clone
            if subfolder:
                # 只克隆特定子目录（需要sparse checkout）
                temp_dir = output_path / "temp_repo"
                subprocess.run(
                    ["git", "clone", "--depth", "1", "--filter=blob:none", 
                     "--sparse", repo_url, str(temp_dir)],
                    check=True,
                    capture_output=True
                )
                subprocess.run(
                    ["git", "sparse-checkout", "set", subfolder],
                    cwd=temp_dir,
                    check=True,
                    capture_output=True
                )
                # 移动文件
                import shutil
                source = temp_dir / subfolder
                if source.exists():
                    for item in source.iterdir():
                        shutil.move(str(item), str(output_path / item.name))
                    shutil.rmtree(temp_dir)
            else:
                # 克隆整个仓库
                subprocess.run(
                    ["git", "clone", "--depth", "1", repo_url, str(output_path)],
                    check=True,
                    capture_output=True
                )
            
            print(f"  ✅ 下载完成")
            return True
        except Exception as e:
            print(f"  ❌ 下载失败: {e}")
            return False
    
    def download_raw_file(self, url: str, output_dir: str, filename: str = None):
        """下载原始文件"""
        output_path = self.base_dir / output_dir
        output_path.mkdir(parents=True, exist_ok=True)
        
        if filename is None:
            filename = url.split('/')[-1]
        
        output_file = output_path / filename
        
        print(f"📥 下载 {url} 到 {output_file}...")
        
        try:
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            with open(output_file, 'wb') as f:
                if total_size > 0:
                    with tqdm(total=total_size, unit='B', unit_scale=True, 
                             desc=f"下载 {filename}") as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                            pbar.update(len(chunk))
                else:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
            
            print(f"  ✅ 下载完成: {output_file}")
            return True
        except Exception as e:
            print(f"  ❌ 下载失败: {e}")
            return False


def main():
    """主下载函数"""
    downloader = DatasetDownloader()
    
    print("="*60)
    print("🚀 开始下载数据集")
    print("="*60)
    print()
    
    # 定义所有需要下载的数据集
    datasets_to_download = [
        # HuggingFace数据集
        {
            'name': 'rlvr-code-data-bash-edited',
            'type': 'huggingface',
            'dataset_name': 'finbarr/rlvr-code-data-bash-edited',
            'output_dir': 'rlvr',
            'split': 'train'  # 通常有train/test split
        },
        {
            'name': 'rlvr-code-data-bash-unedited',
            'type': 'huggingface',
            'dataset_name': 'saurabh5/rlvr-code-data-bash',
            'output_dir': 'rlvr',
            'split': 'train'
        },
        {
            'name': 'qwen3-235b-shell-tasks',
            'type': 'huggingface',
            'dataset_name': 'deathbyknowledge/qwen3-235b-shell-tasks',
            'output_dir': 'qwen'
        },
        {
            'name': 'shellm-V3-simple-unix',
            'type': 'huggingface',
            'dataset_name': 'deathbyknowledge/shellm-V3-simple-unix',
            'output_dir': 'shellm'
        },
        {
            'name': 'text_to_bash',
            'type': 'huggingface',
            'dataset_name': 'yogeshm/text_to_bash',
            'output_dir': 'text_to_bash'
        },
        {
            'name': 'bashtrain',
            'type': 'huggingface',
            'dataset_name': 'ffw123/bashtrain',
            'output_dir': 'bashtrain'
        },
        {
            'name': 'Dans-Toolmaxx-ShellCommands',
            'type': 'huggingface',
            'dataset_name': 'PocketDoc/Dans-Toolmaxx-ShellCommands',
            'output_dir': 'toolmaxx'
        },
        {
            'name': 'stack_edu_shell',
            'type': 'huggingface',
            'dataset_name': 'hongliu9903/stack_edu_shell',
            'output_dir': 'stack_edu_shell',
            'streaming': True  # 大数据集使用流式下载
        },
        {
            'name': 'the-stack-dedup-shell',
            'type': 'huggingface',
            'dataset_name': 'bigcode/the-stack-dedup',
            'output_dir': 'the_stack',
            'split': None,  # the-stack按数据子集组织，需要特殊处理
            'streaming': True,
            'data_files': 'data/shell/*.parquet'  # 指定shell数据文件
        },
        {
            'name': 'dataset_shell_alpaca',
            'type': 'huggingface',
            'dataset_name': 'gayathrimanoj/dataset_shell_alpaca',
            'output_dir': 'shell_alpaca'
        },
        {
            'name': 'dataset_shell',
            'type': 'huggingface',
            'dataset_name': 'gayathrimanoj/dataset_shell',
            'output_dir': 'shell_dataset'
        },
        
        # GitHub仓库
        {
            'name': 'AgentBench-os-interaction',
            'type': 'github',
            'repo_url': 'https://github.com/THUDM/AgentBench.git',
            'output_dir': 'agentbench',
            'subfolder': 'data/os_interaction'
        },
        {
            'name': 'koala-unixfun',
            'type': 'github',
            'repo_url': 'https://github.com/kbensh/koala.git',
            'output_dir': 'koala',
            'subfolder': 'unixfun/scripts'
        },
    ]
    
    success_count = 0
    fail_count = 0
    
    for dataset in datasets_to_download:
        print()
        success = False
        
        if dataset['type'] == 'huggingface':
            success = downloader.download_huggingface_dataset(
                dataset_name=dataset['dataset_name'],
                output_dir=dataset['output_dir'],
                split=dataset.get('split'),
                streaming=dataset.get('streaming', False),
                data_files=dataset.get('data_files')
            )
        elif dataset['type'] == 'github':
            success = downloader.download_github_repo(
                repo_url=dataset['repo_url'],
                output_dir=dataset['output_dir'],
                subfolder=dataset.get('subfolder')
            )
        
        if success:
            success_count += 1
        else:
            fail_count += 1
    
    print()
    print("="*60)
    print(f"✅ 下载完成: {success_count} 成功, {fail_count} 失败")
    print("="*60)
    print()
    print("💡 提示: 如果某些数据集下载失败，可能是网络问题或数据集不可用。")
    print("   系统会自动跳过不可用的数据集，不影响使用。")


if __name__ == '__main__':
    main()

