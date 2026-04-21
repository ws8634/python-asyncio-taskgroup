import asyncio
import time
from typing import Any

# ============================================================
# 1. TaskGroup vs asyncio.gather() 对比
# ============================================================

async def task_success(name: str, delay: float, result: Any):
    """成功执行的任务"""
    print(f"[{time.strftime('%H:%M:%S')}] {name} 开始执行 (延迟 {delay}s)")
    await asyncio.sleep(delay)
    print(f"[{time.strftime('%H:%M:%S')}] {name} 执行完成")
    return result

async def task_fail(name: str, delay: float, error_msg: str):
    """失败的任务"""
    print(f"[{time.strftime('%H:%M:%S')}] {name} 开始执行 (延迟 {delay}s)")
    await asyncio.sleep(delay)
    print(f"[{time.strftime('%H:%M:%S')}] {name} 准备抛出异常: {error_msg}")
    raise RuntimeError(error_msg)

# ============================================================
# 2. asyncio.gather() 行为演示
# ============================================================

async def demo_gather_basic():
    """演示 gather() 的基本行为"""
    print("\n" + "=" * 70)
    print("2.1 asyncio.gather() 基本行为演示")
    print("=" * 70)
    
    try:
        # gather() 默认行为：return_exceptions=False
        results = await asyncio.gather(
            task_success("gather-task1", 1, "数据A"),
            task_fail("gather-task2", 2, "gather 任务失败"),
            task_success("gather-task3", 3, "数据C")
        )
        print(f"gather() 结果: {results}")
    except Exception as e:
        print(f"gather() 捕获到异常: {type(e).__name__}: {e}")
    
    print("\n" + "-" * 70)
    print("2.2 asyncio.gather() 带 return_exceptions=True")
    print("-" * 70)
    
    # gather() 带 return_exceptions=True：异常作为结果返回
    results = await asyncio.gather(
        task_success("gather-task1", 1, "数据A"),
        task_fail("gather-task2", 2, "gather 任务失败"),
        task_success("gather-task3", 3, "数据C"),
        return_exceptions=True
    )
    print(f"gather(return_exceptions=True) 结果: {results}")
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"  任务 {i+1}: 异常 - {result}")
        else:
            print(f"  任务 {i+1}: 成功 - {result}")

# ============================================================
# 3. TaskGroup 行为演示
# ============================================================

async def demo_taskgroup_basic():
    """演示 TaskGroup 的基本行为"""
    print("\n" + "=" * 70)
    print("3.1 asyncio.TaskGroup 基本行为演示")
    print("=" * 70)
    
    tasks = {}
    
    try:
        async with asyncio.TaskGroup() as tg:
            tasks["t1"] = tg.create_task(task_success("tg-task1", 1, "数据A"))
            tasks["t2"] = tg.create_task(task_fail("tg-task2", 2, "TaskGroup 任务失败"))
            tasks["t3"] = tg.create_task(task_success("tg-task3", 3, "数据C"))
        
        # 如果所有任务都成功完成
        results = {name: task.result() for name, task in tasks.items()}
        print(f"TaskGroup 结果: {results}")
        
    except Exception as e:
        print(f"TaskGroup 捕获到异常: {type(e).__name__}: {e}")
        print("\n任务状态检查:")
        for name, task in tasks.items():
            if task.done():
                if task.cancelled():
                    print(f"  {name}: 已被取消")
                elif task.exception() is not None:
                    print(f"  {name}: 异常 - {task.exception()}")
                else:
                    print(f"  {name}: 成功 - {task.result()}")
            else:
                print(f"  {name}: 仍在运行")

# ============================================================
# 4. ExceptionGroup 异常解析与捕获
# ============================================================

async def demo_exceptiongroup():
    """演示 ExceptionGroup 的解析与捕获"""
    print("\n" + "=" * 70)
    print("4. ExceptionGroup 异常解析与捕获")
    print("=" * 70)
    
    # 场景 1: 使用 except* 捕获特定类型的 ExceptionGroup
    print("\n4.1 使用 except* 捕获特定类型的 ExceptionGroup")
    print("-" * 70)
    
    tasks = {}
    
    try:
        async with asyncio.TaskGroup() as tg:
            # 创建多个会失败的任务（都是 RuntimeError）
            tasks["t1"] = tg.create_task(task_fail("multi-fail1", 1, "第一个错误"))
            tasks["t2"] = tg.create_task(task_fail("multi-fail2", 1.5, "第二个错误"))
            tasks["t3"] = tg.create_task(task_fail("multi-fail3", 2, "第三个错误"))
            
    except* RuntimeError as eg:  # 使用 except* 捕获特定类型的 ExceptionGroup
        print(f"\n使用 except* RuntimeError 捕获到 ExceptionGroup:")
        print(f"  异常数量: {len(eg.exceptions)}")
        for i, exc in enumerate(eg.exceptions):
            print(f"  异常 {i+1}: {type(exc).__name__}: {exc}")
    
    # 场景 2: 使用普通 except 捕获 ExceptionGroup 并手动解析
    print("\n4.2 使用普通 except 捕获 ExceptionGroup")
    print("-" * 70)
    
    async def raise_multiple_errors():
        """创建一个包含多种异常的任务"""
        async with asyncio.TaskGroup() as tg:
            tg.create_task(task_fail("error1", 0.5, "错误1"))
            tg.create_task(task_fail("error2", 0.6, "错误2"))
    
    try:
        await raise_multiple_errors()
    except ExceptionGroup as eg:  # 普通的 except 捕获所有 ExceptionGroup
        print(f"\n使用普通 except 捕获到 ExceptionGroup:")
        print(f"  异常类型: {type(eg).__name__}")
        print(f"  异常消息: {eg}")
        print(f"  子异常数量: {len(eg.exceptions)}")
        
        # 遍历所有子异常
        for i, exc in enumerate(eg.exceptions):
            print(f"\n  子异常 {i+1}:")
            print(f"    类型: {type(exc).__name__}")
            print(f"    消息: {exc}")
            
            # 检查是否还有嵌套的 ExceptionGroup
            if isinstance(exc, ExceptionGroup):
                print(f"    嵌套子异常数量: {len(exc.exceptions)}")

    # 演示如何单独解析 ExceptionGroup
    print("\n" + "-" * 70)
    print("4.1 手动解析 ExceptionGroup")
    print("-" * 70)
    
    try:
        # 创建一个包含多种异常类型的 ExceptionGroup
        exc_group = ExceptionGroup(
            "多个任务失败",
            [
                RuntimeError("运行时错误"),
                ValueError("数值错误"),
                TypeError("类型错误"),
                ExceptionGroup(
                    "嵌套异常组",
                    [
                        RuntimeError("嵌套运行时错误"),
                        ZeroDivisionError("除零错误")
                    ]
                )
            ]
        )
        raise exc_group
        
    except ExceptionGroup as eg:
        print(f"原始 ExceptionGroup: {eg}")
        
        # 使用 split() 方法按类型分离异常
        runtime_excs, remaining = eg.split(RuntimeError)
        if runtime_excs:
            print(f"\n分离出的 RuntimeError: {runtime_excs.exceptions}")
        if remaining:
            print(f"剩余异常: {remaining.exceptions}")
        
        # 使用 subgroup() 方法获取特定类型的子组
        subgroup = eg.subgroup(RuntimeError)
        if subgroup:
            print(f"\nRuntimeError 子组: {subgroup.exceptions}")

# ============================================================
# 5. 任务取消机制原理
# ============================================================

async def cancellable_task(name: str, total_delay: float):
    """可取消的任务，演示取消机制"""
    print(f"[{time.strftime('%H:%M:%S')}] {name} 开始执行，总延迟 {total_delay}s")
    
    try:
        # 分段等待，以便能够响应取消
        for i in range(int(total_delay * 10)):  # 每 0.1s 检查一次
            await asyncio.sleep(0.1)
            # 检查是否被取消（可选，asyncio.sleep 会自动抛出 CancelledError）
            
        print(f"[{time.strftime('%H:%M:%S')}] {name} 正常完成")
        return f"{name} 结果"
        
    except asyncio.CancelledError:
        print(f"[{time.strftime('%H:%M:%S')}] {name} 被取消，执行清理操作...")
        # 在这里执行清理操作
        await asyncio.sleep(0.2)  # 模拟清理
        print(f"[{time.strftime('%H:%M:%S')}] {name} 清理完成，重新抛出 CancelledError")
        raise  # 必须重新抛出 CancelledError，否则 TaskGroup 会认为任务成功

async def demo_cancellation_mechanism():
    """演示任务取消机制原理"""
    print("\n" + "=" * 70)
    print("5. 任务取消机制原理演示")
    print("=" * 70)
    
    tasks = {}
    
    try:
        async with asyncio.TaskGroup() as tg:
            # 任务1：快速完成（0.5s）
            tasks["fast"] = tg.create_task(cancellable_task("快速任务", 0.5))
            
            # 任务2：中等速度（1.5s）- 会在中间被取消
            tasks["medium"] = tg.create_task(cancellable_task("中等任务", 1.5))
            
            # 任务3：慢速（3s）- 会被取消
            tasks["slow"] = tg.create_task(cancellable_task("慢速任务", 3))
            
            # 任务4：在 1s 时抛出异常，触发取消
            tasks["fail"] = tg.create_task(task_fail("触发任务", 1, "触发取消的异常"))
            
    except ExceptionGroup as eg:
        print(f"\n捕获到 ExceptionGroup: {eg}")
        
    print("\n最终任务状态:")
    for name, task in tasks.items():
        if task.done():
            if task.cancelled():
                print(f"  {name}: 已被取消")
            elif task.exception() is not None:
                print(f"  {name}: 异常 - {task.exception()}")
            else:
                try:
                    print(f"  {name}: 成功 - {task.result()}")
                except Exception as e:
                    print(f"  {name}: 获取结果时异常 - {e}")
        else:
            print(f"  {name}: 仍在运行")

# ============================================================
# 6. 多异常场景
# ============================================================

async def demo_multiple_exceptions():
    """演示多异常场景"""
    print("\n" + "=" * 70)
    print("6. 多异常场景演示")
    print("=" * 70)
    
    # 定义会抛出不同异常的任务
    async def raise_value_error():
        await asyncio.sleep(1.5)
        raise ValueError("数值错误")
    
    async def raise_type_error():
        await asyncio.sleep(2)
        raise TypeError("类型错误")
    
    # 场景 1: 使用 except* 分别捕获不同类型的异常
    print("\n6.1 使用 except* 分别捕获不同类型的异常")
    print("-" * 70)
    
    async def demo_except_star():
        """演示 except* 的用法"""
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            # 不同类型的异常
            tasks["runtime"] = tg.create_task(task_fail("RuntimeError任务", 1, "运行时错误"))
            tasks["value"] = tg.create_task(raise_value_error())
            tasks["type"] = tg.create_task(raise_type_error())
            # 一个成功的任务
            tasks["success"] = tg.create_task(task_success("成功任务", 0.5, "成功数据"))
        return tasks
    
    try:
        tasks = await demo_except_star()
    except* RuntimeError as eg:
        print(f"\n[except* RuntimeError] 捕获到 {len(eg.exceptions)} 个 RuntimeError:")
        for exc in eg.exceptions:
            print(f"  - {exc}")
    except* ValueError as eg:
        print(f"\n[except* ValueError] 捕获到 {len(eg.exceptions)} 个 ValueError:")
        for exc in eg.exceptions:
            print(f"  - {exc}")
    except* TypeError as eg:
        print(f"\n[except* TypeError] 捕获到 {len(eg.exceptions)} 个 TypeError:")
        for exc in eg.exceptions:
            print(f"  - {exc}")
    
    # 场景 2: 使用普通 except 捕获 ExceptionGroup 并手动处理
    print("\n6.2 使用普通 except 捕获 ExceptionGroup 并手动处理")
    print("-" * 70)
    
    async def demo_normal_except():
        """演示普通 except 的用法"""
        tasks = {}
        async with asyncio.TaskGroup() as tg:
            tasks["runtime"] = tg.create_task(task_fail("RuntimeError任务", 0.5, "运行时错误"))
            tasks["value"] = tg.create_task(raise_value_error())
            tasks["success"] = tg.create_task(task_success("成功任务", 0.3, "成功数据"))
        return tasks
    
    try:
        tasks = await demo_normal_except()
    except ExceptionGroup as eg:
        print(f"\n[普通 except] 捕获到 ExceptionGroup:")
        print(f"  总异常数: {len(eg.exceptions)}")
        
        # 手动按类型分类
        runtime_errors = []
        value_errors = []
        other_errors = []
        
        for exc in eg.exceptions:
            if isinstance(exc, RuntimeError):
                runtime_errors.append(exc)
            elif isinstance(exc, ValueError):
                value_errors.append(exc)
            else:
                other_errors.append(exc)
        
        print(f"\n  分类统计:")
        print(f"    RuntimeError: {len(runtime_errors)} 个")
        print(f"    ValueError: {len(value_errors)} 个")
        print(f"    其他异常: {len(other_errors)} 个")
        
        # 打印详细信息
        if runtime_errors:
            print(f"\n  RuntimeError 详情:")
            for exc in runtime_errors:
                print(f"    - {exc}")
        if value_errors:
            print(f"\n  ValueError 详情:")
            for exc in value_errors:
                print(f"    - {exc}")
    
    # 场景 3: 演示嵌套的 ExceptionGroup
    print("\n6.3 嵌套的 ExceptionGroup")
    print("-" * 70)
    
    async def nested_task_group():
        """嵌套的 TaskGroup"""
        async with asyncio.TaskGroup() as inner_tg:
            inner_tg.create_task(task_fail("内部任务1", 0.3, "内部错误1"))
            inner_tg.create_task(task_fail("内部任务2", 0.4, "内部错误2"))
    
    async def outer_task_group():
        """外部的 TaskGroup"""
        async with asyncio.TaskGroup() as outer_tg:
            outer_tg.create_task(nested_task_group())
            outer_tg.create_task(task_fail("外部任务", 0.5, "外部错误"))
    
    try:
        await outer_task_group()
    except ExceptionGroup as eg:
        print(f"\n捕获到嵌套的 ExceptionGroup:")
        print(f"  顶层异常数: {len(eg.exceptions)}")
        
        def print_exception_group(eg, indent=0):
            """递归打印 ExceptionGroup"""
            prefix = "  " * indent
            for i, exc in enumerate(eg.exceptions):
                if isinstance(exc, ExceptionGroup):
                    print(f"{prefix}  子异常组 {i+1}: {exc.message}")
                    print(f"{prefix}    包含 {len(exc.exceptions)} 个子异常")
                    print_exception_group(exc, indent + 1)
                else:
                    print(f"{prefix}  子异常 {i+1}: {type(exc).__name__}: {exc}")
        
        print_exception_group(eg)

# ============================================================
# 7. 超时场景
# ============================================================

async def long_running_task(name: str, duration: float):
    """长时间运行的任务"""
    print(f"[{time.strftime('%H:%M:%S')}] {name} 开始执行，预计需要 {duration}s")
    try:
        await asyncio.sleep(duration)
        print(f"[{time.strftime('%H:%M:%S')}] {name} 完成")
        return f"{name} 结果"
    except asyncio.CancelledError:
        print(f"[{time.strftime('%H:%M:%S')}] {name} 被取消（可能因为超时）")
        raise

async def demo_timeout_scenarios():
    """演示超时场景"""
    print("\n" + "=" * 70)
    print("7. 超时场景演示")
    print("=" * 70)
    
    # 场景 1: 使用 asyncio.wait_for 设置单个任务超时
    print("\n7.1 单个任务超时 (asyncio.wait_for)")
    print("-" * 70)
    
    try:
        # 设置 2 秒超时，但任务需要 5 秒
        result = await asyncio.wait_for(long_running_task("超时任务", 5), timeout=2)
        print(f"任务结果: {result}")
    except asyncio.TimeoutError:
        print(f"[{time.strftime('%H:%M:%S')}] 任务超时！")
    
    # 场景 2: TaskGroup 中的超时
    print("\n7.2 TaskGroup 中的超时处理")
    print("-" * 70)
    
    tasks = {}
    
    try:
        # 使用 asyncio.timeout 上下文管理器设置整个 TaskGroup 的超时
        async with asyncio.timeout(2):  # 2 秒超时
            async with asyncio.TaskGroup() as tg:
                tasks["fast"] = tg.create_task(long_running_task("快速任务", 1))
                tasks["medium"] = tg.create_task(long_running_task("中等任务", 3))
                tasks["slow"] = tg.create_task(long_running_task("慢速任务", 5))
                
    except asyncio.TimeoutError:
        print(f"[{time.strftime('%H:%M:%S')}] TaskGroup 超时！")
        
    print("\n超时后的任务状态:")
    for name, task in tasks.items():
        if task.done():
            if task.cancelled():
                print(f"  {name}: 已被取消（超时导致）")
            elif task.exception() is not None:
                print(f"  {name}: 异常 - {task.exception()}")
            else:
                print(f"  {name}: 成功 - {task.result()}")
        else:
            print(f"  {name}: 仍在运行（不应该出现）")
    
    # 场景 3: 结合 TaskGroup 和 wait_for 的更细粒度控制
    print("\n7.3 TaskGroup 中单个任务的超时处理")
    print("-" * 70)
    
    async def task_with_timeout(name: str, duration: float, timeout: float):
        """包装任务，添加超时"""
        try:
            return await asyncio.wait_for(long_running_task(name, duration), timeout=timeout)
        except asyncio.TimeoutError:
            print(f"[{time.strftime('%H:%M:%S')}] {name} 自身超时")
            raise  # 重新抛出，让 TaskGroup 处理
    
    tasks = {}
    
    try:
        async with asyncio.TaskGroup() as tg:
            # 任务1: 1秒完成，给2秒超时（会成功）
            tasks["t1"] = tg.create_task(task_with_timeout("任务1", 1, 2))
            
            # 任务2: 5秒完成，给2秒超时（会超时失败）
            tasks["t2"] = tg.create_task(task_with_timeout("任务2", 5, 2))
            
            # 任务3: 3秒完成，但会因为任务2失败而被取消
            tasks["t3"] = tg.create_task(task_with_timeout("任务3", 3, 10))
            
    except ExceptionGroup as eg:
        print(f"\n捕获到 ExceptionGroup: {eg}")
        for exc in eg.exceptions:
            if isinstance(exc, asyncio.TimeoutError):
                print(f"  - 包含 TimeoutError（任务超时）")
            else:
                print(f"  - {type(exc).__name__}: {exc}")
                
    print("\n最终状态:")
    for name, task in tasks.items():
        if task.done():
            if task.cancelled():
                print(f"  {name}: 已被取消（其他任务失败导致）")
            elif task.exception() is not None:
                exc = task.exception()
                if isinstance(exc, asyncio.TimeoutError):
                    print(f"  {name}: 自身超时失败")
                else:
                    print(f"  {name}: {type(exc).__name__}: {exc}")
            else:
                print(f"  {name}: 成功 - {task.result()}")

# ============================================================
# 8. 对比总结演示
# ============================================================

async def demo_comparison_summary():
    """对比 TaskGroup 和 gather() 的总结"""
    print("\n" + "=" * 70)
    print("8. TaskGroup vs gather() 对比总结")
    print("=" * 70)
    
    print("""
╔══════════════════════════════════════════════════════════════════════════╗
║                         关键特性对比                                         ║
╠════════════════╦══════════════════════════╦══════════════════════════════╣
║     特性        ║      TaskGroup           ║      asyncio.gather()         ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 引入版本       ║ Python 3.11+             ║ Python 3.7+                   ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 异常处理       ║ 抛出 ExceptionGroup       ║ 抛出第一个异常                 ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 取消机制       ║ 任何任务失败时取消所有    ║ 默认：第一个异常时取消所有      ║
║                ║ 未完成的任务              ║ return_exceptions=True：不取消  ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 异常收集       ║ 收集所有异常              ║ 默认：只传播第一个异常          ║
║                ║                           ║ return_exceptions=True：收集所有 ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 上下文管理     ║ 支持 async with           ║ 不支持                         ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 任务创建       ║ tg.create_task()          ║ 直接传递协程对象                ║
╠════════════════╬══════════════════════════╬══════════════════════════════╣
║ 推荐场景       ║ 结构化并发、错误处理      ║ 简单并发、需要灵活控制          ║
╚════════════════╩══════════════════════════╩══════════════════════════════╝
""")
    
    print("""
核心行为差异：
1. TaskGroup:
   - 结构化并发的最佳实践
   - "全部成功或全部失败"的事务语义
   - 异常以 ExceptionGroup 形式收集，便于细粒度处理
   - 与上下文管理器配合，自动管理任务生命周期

2. asyncio.gather():
   - 更灵活的并发控制
   - 可选择 return_exceptions=True 来收集所有异常
   - 但异常处理不如 TaskGroup 直观
   - 没有上下文管理器的生命周期管理
""")

# ============================================================
# 主函数
# ============================================================

async def main():
    print("=" * 70)
    print("asyncio.TaskGroup 高级特性完整演示")
    print("=" * 70)
    print(f"Python 版本: {__import__('sys').version}")
    print(f"开始时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 按顺序运行所有演示
    await demo_gather_basic()           # 2. gather() 行为
    await demo_taskgroup_basic()         # 3. TaskGroup 行为
    await demo_exceptiongroup()          # 4. ExceptionGroup 解析
    await demo_cancellation_mechanism()  # 5. 取消机制原理
    await demo_multiple_exceptions()     # 6. 多异常场景
    await demo_timeout_scenarios()       # 7. 超时场景
    await demo_comparison_summary()      # 8. 对比总结
    
    print("\n" + "=" * 70)
    print(f"演示完成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
