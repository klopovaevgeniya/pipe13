from django.shortcuts import render, redirect, get_object_or_404
from core.decorators import role_required
from core.models import (
    Employee,
    Project,
    ManagerProjectNotification,
    ProjectParticipant,
    EmployeeProjectAssignmentNotification,
    ProjectChatMessageNotification,
)
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone


@role_required(["project_manager"])
def manager_projects_list(request):
    # Получаем объект Employee для текущего пользователя
    employee = Employee.objects.filter(
        employee_user_id=request.session.get("user_id")
    ).first()
    if not employee:
        return redirect("access_denied")

    # Список уведомлений для менеджера
    unseen_notifications = ManagerProjectNotification.objects.filter(
        manager=employee, seen=False
    )
    new_project_ids = list(unseen_notifications.values_list("project_id", flat=True))

    # Отметим уведомления как прочитанные — при открытии вкладки проектов точка должна пропасть
    if unseen_notifications.exists():
        with transaction.atomic():
            unseen_notifications.update(seen=True)

    projects = (
        Project.objects.select_related("status", "type", "manager")
        .filter(manager=employee)
        .order_by("-created_at")
    )

    # Получаем непрочитанные сообщения в чате для каждого проекта
    projects_data = []
    for project in projects:
        unread_messages = ProjectChatMessageNotification.objects.filter(
            project=project, employee=employee, seen=False
        ).count()
        projects_data.append(
            {"project": project, "unread_chat_messages": unread_messages}
        )

    # Общее количество непрочитанных сообщений в чатах (для индикатора на вкладке)
    manager_new_chat_count = ProjectChatMessageNotification.objects.filter(
        employee=employee, seen=False
    ).count()

    # Отметить уведомления чата как прочитанные при открытии вкладки проектов
    if manager_new_chat_count > 0:
        with transaction.atomic():
            ProjectChatMessageNotification.objects.filter(
                employee=employee, seen=False
            ).update(seen=True)

    return render(
        request,
        "manager/projects/list.html",
        {
            "projects_data": projects_data,
            "new_project_ids": new_project_ids,
            "manager_new_chat_count": manager_new_chat_count,
            "manager_new_projects_count": len(new_project_ids),
        },
    )


@role_required(["project_manager"])
def manager_project_detail(request, pk):
    """Детальная информация о проекте с возможностью назначения сотрудников."""
    # Получаем объект Employee для текущего пользователя
    employee = Employee.objects.filter(
        employee_user_id=request.session.get("user_id")
    ).first()
    if not employee:
        return redirect("access_denied")

    # Получаем проект
    project = get_object_or_404(Project, id=pk, manager=employee)

    # Обработка удаления участника
    if request.method == "POST" and "participant_id" in request.POST:
        participant_id = request.POST.get("participant_id")
        try:
            participant = ProjectParticipant.objects.get(
                id=participant_id, project=project
            )
            participant.delete()
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {"success": True, "message": "Сотрудник удален из проекта"}
                )
            else:
                return redirect("manager_project_detail", pk=pk)
        except ProjectParticipant.DoesNotExist:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {"success": False, "message": "Участник не найден"}, status=404
                )

    # Получаем уже назначенных сотрудников на проект
    assigned_employees = ProjectParticipant.objects.filter(project=project).values_list(
        "employee_id", flat=True
    )

    # Получаем всех доступных сотрудников для назначения
    available_employees = Employee.objects.filter(is_active=True).exclude(
        id__in=assigned_employees
    )

    # Получаем уже назначенных сотрудников с полной информацией
    participants = ProjectParticipant.objects.filter(project=project).select_related(
        "employee", "employee__position"
    )

    # Обработка добавления нового участника
    if request.method == "POST" and "employee_id" in request.POST:
        employee_id = request.POST.get("employee_id")

        if employee_id:
            selected_employee = get_object_or_404(Employee, id=employee_id)

            # Роль в проекте = должность сотрудника
            role = (
                selected_employee.position.name
                if selected_employee.position
                else "Team Member"
            )

            # Создаем участие в проекте
            try:
                with transaction.atomic():
                    ProjectParticipant.objects.create(
                        project=project, employee=selected_employee, role=role
                    )

                    # Создаем уведомление для сотрудника
                    EmployeeProjectAssignmentNotification.objects.create(
                        employee=selected_employee,
                        project=project,
                        seen=False,
                        created_at=timezone.now(),
                    )

                # Возвращаем успешный ответ
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse(
                        {
                            "success": True,
                            "message": "Сотрудник успешно назначен на проект",
                        }
                    )
                else:
                    return redirect("manager_project_detail", pk=pk)
            except Exception as e:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse(
                        {"success": False, "message": str(e)}, status=400
                    )

    context = {
        "project": project,
        "participants": participants,
        "available_employees": available_employees,
    }

    return render(request, "manager/projects/detail.html", context)
