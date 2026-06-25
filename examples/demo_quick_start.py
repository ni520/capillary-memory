#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
血管状记忆系统 - 5分钟快速体验 Demo

运行方式:
    python demo_quick_start.py

本脚本将演示:
1. 记住关键信息（事实 vs 推理分离）
2. 场景推理链
3. 项目管理(L1精炼包)
4. 自动遗忘机制
5. 推理验证（用户确认推理升级为事实）
6. 用户画像
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.memory import MemorySystem
import time


def print_section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def demo_basic_memory():
    print_section("📝 演示1: 基础记忆 - 记住关键信息（事实/推理分离）")

    ms = MemorySystem()

    print("\n[1] 记住事实（用户确认过的信息）...")
    result = ms.remember_tag(
        tag="摄影师老王",
        context="西湖拍照时的摄影师,技术很好,擅长人像",
        source="fact",
        confidence=1.0
    )
    print(f"   ✅ 结果: {result['status']} (事实, 置信度: {result['confidence']})")

    print("\n[2] 记住推理（系统推测的信息）...")
    result = ms.remember_tag(
        tag="天气很好",
        context="推测那天天气晴朗,光线好",
        source="inference",
        confidence=0.3
    )
    print(f"   ✅ 结果: {result['status']} (推理, 置信度: {result['confidence']})")

    print("\n[3] 回忆'西湖'相关信息...")
    recall_result = ms.recall("西湖")
    print(f"   📋 事实: {len(recall_result['results']['facts'])} 条")
    print(f"   📋 推理: {len(recall_result['results']['inferences'])} 条")
    print(f"   📋 总记忆: {recall_result['total']} 条")

    return ms


def demo_auto_extract(ms):
    print_section("🤖 演示2: 自动提取 - AI智能判断该记什么")

    test_texts = [
        "我明天要去杭州出差,需要订高铁票",
        "刚吃完饭",
        "决定采用A方案,预算5000元",
        "今天天气还行",
    ]

    for i, text in enumerate(test_texts, 1):
        print(f"\n[{i}] 分析文本: '{text}'")
        result = ms.auto_extract(text)
        if result.get('status') == 'extract_complete':
            tags = result.get('extracted', [])
            print(f"   ✅ 已记住 {len(tags)} 个标签 (来源: {result.get('source', 'fact')}, 置信度: {result.get('confidence', 1.0)})")
        else:
            print(f"   ⏭️  {result.get('reason', '跳过记录')}")


def demo_project_management(ms):
    print_section("📊 演示3: 项目管理 - L1精炼包")

    print("\n[1] 创建项目 '电商运营优化'...")
    project = ms.create_project("电商运营优化")
    project_id = project["project_id"]
    print(f"   ✅ 项目ID: {project_id}")

    print("\n[2] 添加任务节点...")
    node1 = ms.add_node(project_id, "竞品分析")
    print(f"   ✅ 节点1: {node1['node_id']}")

    node2 = ms.add_node(project_id, "标题优化", parent_id=node1["node_id"])
    print(f"   ✅ 节点2: {node2['node_id']} (父节点: 竞品分析)")

    print("\n[3] 完成节点,生成精炼包...")
    summary_text = "通过分析10个竞品,发现核心关键词'透气'点击率高30%,建议加入标题"
    ms.complete_node(node2["node_id"], summary_text)
    print(f"   ✅ 精炼包已生成")

    print("\n[4] 查看项目总结...")
    summary = ms.project_summary(project_id)
    print(f"   📋 节点数: {len(summary['nodes'])}")
    for node in summary['nodes']:
        print(f"      - {node['name']}: {node['summary'][:40]}...")


def demo_scene_reasoning(ms):
    print_section("🎭 演示4: 场景推理链")

    scenes = ["约会", "堵车", "面试"]

    for scene_name in scenes:
        print(f"\n[场景] {scene_name}")
        # 直接用 _trigger_scene_reasoning
        scene = ms._trigger_scene_reasoning(scene_name)
        if scene:
            print(f"   ➡️  正向流程: {scene['forward'][:50]}...")
            print(f"   😊 典型情绪: {scene['emotion']}")


def demo_verify_inference(ms):
    print_section("✅ 演示5: 推理验证 - 用户确认推理升级为事实")

    print("\n[1] 查看当前推理统计...")
    stats = ms.get_inference_stats()
    print(f"   📊 事实数: {stats['facts']}")
    print(f"   📊 推理数: {stats['inferences']}")
    print(f"   📊 推理平均置信度: {stats['avg_inference_confidence']}")

    print("\n[2] 假设用户确认'天气很好'是事实...")
    result = ms.verify_inference("天气很好", "demo_user")
    if result.get('status') == 'verified':
        print(f"   ✅ 推理已升级为事实! (置信度: {result['confidence']})")
    else:
        print(f"   ℹ️  {result.get('message', '标签不存在或已是事实')}")

    print("\n[3] 再次查看推理统计...")
    stats = ms.get_inference_stats()
    print(f"   📊 事实数: {stats['facts']}")
    print(f"   📊 推理数: {stats['inferences']}")


def demo_forgetting(ms):
    print_section("⏳ 演示6: 透明度遗忘")

    print("\n[1] 触发自动遗忘...")
    forget_result = ms.auto_forget()
    print(f"   ✅ 遗忘完成")
    print(f"   📊 归档标签数: {forget_result['archived']}")
    print(f"   📊 当前L0标签数: {forget_result['current_l0']}")

    tags = ms.list_tags()
    if 'tags' in tags:
        print(f"\n[2] 当前标签列表:")
        for t in tags['tags'][:5]:
            print(f"   - {t['tag']} (来源: {t['source']}, 置信度: {t['confidence']})")


def main():
    print("\n" + "🩸" * 30)
    print("  血管状记忆系统 - 5分钟快速体验")
    print("  推理优先 | 事实/推理分离 | 验证闭环")
    print("🩸" * 30)

    ms = MemorySystem()

    input("\n▶️  按回车开始 [演示1: 基础记忆]...")
    demo_basic_memory()

    input("\n▶️  按回车继续 [演示2: 自动提取]...")
    demo_auto_extract(ms)

    input("\n▶️  按回车继续 [演示3: 项目管理]...")
    demo_project_management(ms)

    input("\n▶️  按回车继续 [演示4: 场景推理链]...")
    demo_scene_reasoning(ms)

    input("\n▶️  按回车继续 [演示5: 推理验证]...")
    demo_verify_inference(ms)

    input("\n▶️  按回车继续 [演示6: 遗忘机制]...")
    demo_forgetting(ms)

    print_section("🎉 演示完成!")
    print("\n💡 核心概念:")
    print("   ✅ 事实 (Fact): 用户确认过的信息, 置信度 1.0")
    print("   ⚠️ 推理 (Inference): 系统推测的信息, 置信度 0.3")
    print("   🔄 验证闭环: 用户确认 → 推理升级为事实")
    print("\n📚 更多信息: https://github.com/ni520/capillary-memory")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()