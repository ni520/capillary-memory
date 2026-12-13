#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GX 血管状记忆系统 - 性能测试脚本
测试修复后的版本
"""

import sys
import time
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.memory import MemorySystem

def test_basic_operations():
    """测试基础操作"""
    print("\n" + "="*60)
    print("📝 测试1: 基础记忆操作")
    print("="*60)
    
    ms = MemorySystem()
    
    # 测试记住标签
    start = time.time()
    result = ms.remember_tag("测试客户", "年消费50万的大客户", importance=0.9)
    elapsed = time.time() - start
    print(f"✅ remember_tag: {elapsed*1000:.1f}ms - {result.get('status', 'OK')}")
    
    # 测试回忆
    start = time.time()
    result = ms.recall("客户")
    elapsed = time.time() - start
    print(f"✅ recall: {elapsed*1000:.1f}ms - 召回 {result.get('total', 0)} 条记录")
    
    # 测试自动提取
    start = time.time()
    result = ms.auto_extract("我明天要去北京出差三天")
    elapsed = time.time() - start
    print(f"✅ auto_extract: {elapsed*1000:.1f}ms - {result.get('status')}")
    
    return ms

def test_inference_engine(ms):
    """测试推理引擎"""
    print("\n" + "="*60)
    print("🧠 测试2: 推理与事实验证")
    print("="*60)
    
    # 测试分类
    from core.inference import InferenceEngine
    engine = InferenceEngine()
    
    test_cases = [
        ("我确定客户喜欢蓝色", "fact"),
        ("客户可能喜欢红色", "inference"),
        ("预算大概是50万", "inference"),
        ("确认会议时间是周三", "fact"),
    ]
    
    for text, expected in test_cases:
        source, conf = engine.classify_source(text)
        status = "✅" if source == expected else "❌"
        print(f"{status} '{text[:15]}...' → {source} (conf={conf:.1f})")
    
    # 测试验证
    ms.remember_tag("待验证推理", "推测客户预算50万", source="inference", confidence=0.3)
    result = ms.verify_inference("待验证推理", "sess_test_001")
    print(f"✅ verify_inference: {result.get('status')}")
    
    # 测试冲突检测
    result = ms.check_conflict("测试客户", "新的上下文信息")
    print(f"✅ check_conflict: {'有冲突' if result.get('has_conflict') else '无冲突'}")
    
    # 获取统计
    stats = ms.get_inference_stats()
    print(f"📊 统计: {stats.get('facts')} 事实, {stats.get('inferences')} 推理")

def test_project_management(ms):
    """测试项目管理"""
    print("\n" + "="*60)
    print("📊 测试3: 项目管理（L1精炼包）")
    print("="*60)
    
    start = time.time()
    project = ms.create_project("测试项目")
    elapsed = time.time() - start
    print(f"✅ create_project: {elapsed*1000:.1f}ms - ID: {project.get('project_id')}")
    
    if 'project_id' in project:
        start = time.time()
        node = ms.add_node(project['project_id'], "任务节点")
        elapsed = time.time() - start
        print(f"✅ add_node: {elapsed*1000:.1f}ms - ID: {node.get('node_id')}")
        
        if 'node_id' in node:
            start = time.time()
            result = ms.complete_node(node['node_id'], "任务完成总结")
            elapsed = time.time() - start
            print(f"✅ complete_node: {elapsed*1000:.1f}ms")
            
            start = time.time()
            summary = ms.project_summary(project['project_id'])
            elapsed = time.time() - start
            print(f"✅ project_summary: {elapsed*1000:.1f}ms - {len(summary.get('nodes', []))} 个节点")

def test_scene_reasoning(ms):
    """测试场景推理"""
    print("\n" + "="*60)
    print("🎭 测试4: 场景推理链")
    print("="*60)
    
    scenes = ["约会", "堵车", "面试"]
    
    for scene_name in scenes:
        start = time.time()
        result = ms._trigger_scene_reasoning(scene_name)
        elapsed = time.time() - start
        
        if result:
            print(f"✅ '{scene_name}': {elapsed*1000:.1f}ms")
            print(f"   正向: {result['forward'][:30]}...")
        else:
            print(f"⚠️  '{scene_name}': 未找到场景包")

def test_context_injection(ms):
    """测试上下文注入"""
    print("\n" + "="*60)
    print("💉 测试5: 自动上下文注入")
    print("="*60)
    
    start = time.time()
    context = ms.inject_context("我想了解一下西湖拍照的情况")
    elapsed = time.time() - start
    
    print(f"✅ inject_context: {elapsed*1000:.1f}ms")
    print(f"   生成长度: {len(context)} 字符")
    if len(context) > 100:
        print(f"   预览: {context[:100]}...")

def test_performance_benchmark(ms):
    """性能基准测试"""
    print("\n" + "="*60)
    print("⚡ 测试6: 性能基准（批量操作）")
    print("="*60)
    
    # 批量写入测试
    n_tags = 100
    start = time.time()
    for i in range(n_tags):
        ms.remember_tag(f"性能测试{i}", f"测试内容{i}", importance=0.5)
    elapsed = time.time() - start
    avg_ms = (elapsed / n_tags) * 1000
    print(f"📝 批量写入 {n_tags} 条: {elapsed:.2f}s (平均 {avg_ms:.1f}ms/条)")
    
    # 批量查询测试
    n_queries = 50
    start = time.time()
    for i in range(n_queries):
        ms.recall(f"测试{i % 10}")
    elapsed = time.time() - start
    avg_ms = (elapsed / n_queries) * 1000
    print(f"🔍 批量查询 {n_queries} 次: {elapsed:.2f}s (平均 {avg_ms:.1f}ms/次)")
    
    # 遗忘测试
    start = time.time()
    result = ms.auto_forget()
    elapsed = time.time() - start
    print(f"🔄 auto_forget: {elapsed*1000:.1f}ms")

def main():
    """主测试流程"""
    print("\n" + "🩸"*30)
    print("  GX 血管状记忆系统 - 性能测试")
    print("🩸"*30)
    print("\n开始全面测试...\n")
    
    try:
        # 测试1: 基础操作
        ms = test_basic_operations()
        
        # 测试2: 推理引擎
        test_inference_engine(ms)
        
        # 测试3: 项目管理
        test_project_management(ms)
        
        # 测试4: 场景推理
        test_scene_reasoning(ms)
        
        # 测试5: 上下文注入
        test_context_injection(ms)
        
        # 测试6: 性能基准
        test_performance_benchmark(ms)
        
        print("\n" + "="*60)
        print("🎉 所有测试完成！")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
