import asyncio
import time

async def task1():
    print(f"[{time.strftime('%H:%M:%S')}] task1 开始执行")
    await asyncio.sleep(1)
    print(f"[{time.strftime('%H:%M:%S')}] task1 执行完成")
    return "数据A"

async def task2():
    print(f"[{time.strftime('%H:%M:%S')}] task2 开始执行")
    await asyncio.sleep(2)
    print(f"[{time.strftime('%H:%M:%S')}] task2 准备抛出异常")
    raise RuntimeError("task2 执行失败")

async def task3():
    print(f"[{time.strftime('%H:%M:%S')}] task3 开始执行")
    await asyncio.sleep(3)
    print(f"[{time.strftime('%H:%M:%S')}] task3 执行完成")
    return "数据C"

async def main():
    print(f"[{time.strftime('%H:%M:%S')}] 主程序开始")
    print("=" * 50)
    
    try:
        async with asyncio.TaskGroup() as tg:
            t1 = tg.create_task(task1())
            t2 = tg.create_task(task2())
            t3 = tg.create_task(task3())
        
        # 如果所有任务都成功完成，获取结果
        results = [t1.result(), t2.result(), t3.result()]
        print(f"[{time.strftime('%H:%M:%S')}] 所有任务完成，结果: {results}")
        
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] 捕获到异常: {type(e).__name__}: {e}")
        print("=" * 50)
        
        # 检查各个任务的状态
        tasks_to_check = [t1, t2, t3]
        task_names = ["task1", "task2", "task3"]
        
        for task, name in zip(tasks_to_check, task_names):
            if task.done():
                if task.cancelled():
                    print(f"[{time.strftime('%H:%M:%S')}] {name} 已被取消")
                elif task.exception() is not None:
                    print(f"[{time.strftime('%H:%M:%S')}] {name} 出现异常: {task.exception()}")
                else:
                    print(f"[{time.strftime('%H:%M:%S')}] {name} 完成，结果: {task.result()}")
            else:
                print(f"[{time.strftime('%H:%M:%S')}] {name} 仍在运行")
    
    print("=" * 50)
    print(f"[{time.strftime('%H:%M:%S')}] 主程序结束")

if __name__ == "__main__":
    asyncio.run(main())
