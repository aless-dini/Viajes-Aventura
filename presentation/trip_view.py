"""How reservations and the trip progress (with its history) are shown."""

from presentation.console import day, money

STAGE_MARKS = {None: "[ ] pendiente", "in_progress": "[>] en curso",
               "completed": "[x] completada"}


def _moment(value):
    return value.strftime("%d-%m-%Y %H:%M") if value else "-"


def print_reservations(output, reservations, empty_message="No hay reservas."):
    if not reservations:
        output(empty_message)
        return
    output(f"{'N°':>4}  {'Salida':>6}  {'Paquete':<18} {'Inicio':<11} {'Término':<11} "
           f"{'Pas.':>4} {'Total':>11}  Estado")
    for item in reservations:
        output(f"{item.reservation_id:>4}  {item.departure_id:>6}  {item.package_name:<18} "
               f"{day(item.start_date):<11} {day(item.end_date):<11} "
               f"{item.passengers:>4} {money(item.total_cost):>11}  {item.status_name}")


def print_stages(output, stages, numbered=False):
    """One block per passenger; each stage shows when it changed and who recorded it."""
    current, number = None, 0
    for stage in stages:
        if stage.passenger_id != current:
            current, number = stage.passenger_id, number + 1
            prefix = f"{number}. " if numbered else ""
            output(f"\n{prefix}{stage.passenger_name} ({stage.document_id})")
        output(f"   Etapa {stage.visit_order}. {stage.destination:<15} "
               f"{STAGE_MARKS.get(stage.status, stage.status)}")
        if stage.started_at:
            output(f"        inicio:  {_moment(stage.started_at)} · registró {stage.started_by}")
        if stage.completed_at:
            output(f"        término: {_moment(stage.completed_at)} · "
                   f"registró {stage.completed_by or '-'}")
