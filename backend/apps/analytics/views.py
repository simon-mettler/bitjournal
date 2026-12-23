from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.signals.models import Signal

from .calculations import available_calculations
from .models import (
    WIDGET_SIGNALS_PREFETCH,
    AnalyticsBoard,
    AnalyticsWidget,
    SignalStatsLayout,
)
from .serializers import (
    AnalyticsBoardCreateSerializer,
    AnalyticsBoardReorderSerializer,
    AnalyticsBoardSerializer,
    AnalyticsBoardUpdateSerializer,
    AnalyticsWidgetCreateSerializer,
    AnalyticsWidgetSerializer,
    AnalyticsWidgetWriteSerializer,
    SignalStatsLayoutSerializer,
    SignalStatsQuerySerializer,
    TimezoneQuerySerializer,
)
from .services import get_signal_stats, get_widget_values, resolve_period
from .stats_layout import resolve_layout


class SignalStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, signal_id):
        query = SignalStatsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data

        signal = get_object_or_404(Signal, pk=signal_id, user=request.user)
        period = resolve_period(
            timeframe=params['timeframe'],
            period_start=params['period_start'],
            tz=ZoneInfo(params['tz']),
        )
        calculation = params.get('calculation')
        if calculation and calculation not in available_calculations(signal):
            raise ValidationError({'calculation': 'This calculation is not available for the signal.'})
        stats = get_signal_stats(signal, request.user, period, calculation=calculation)

        return Response({
            'signal': {
                'id': signal.id,
                'summary_method': signal.summary_method,
            },
            'period': {
                'start': period.start_local.isoformat(),
                'end': period.end_local.isoformat(),
                'timeframe': period.timeframe,
            },
            'layout': resolve_layout(signal, getattr(signal, 'stats_layout', None)),
            **stats,
        })


class SignalStatsLayoutView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, signal_id):
        signal = get_object_or_404(Signal, pk=signal_id, user=request.user)
        serializer = SignalStatsLayoutSerializer(data=request.data, context={'signal': signal})
        serializer.is_valid(raise_exception=True)
        layout, _ = SignalStatsLayout.objects.update_or_create(
            signal=signal, defaults=serializer.validated_data)
        return Response(resolve_layout(signal, layout))

    def delete(self, request, signal_id):
        signal = get_object_or_404(Signal, pk=signal_id, user=request.user)
        SignalStatsLayout.objects.filter(signal=signal).delete()
        return Response(resolve_layout(signal, None))


class AnalyticsBoardViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'delete', 'head', 'options']  # no PATCH: full replace via PUT

    def get_queryset(self):
        return (
            AnalyticsBoard.objects
            .filter(user=self.request.user)
            .prefetch_related(
                'widgets__widget_signals__signal__range_config',
                'widgets__widget_signals__signal__value_config',
            )
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return AnalyticsBoardCreateSerializer
        if self.action == 'update':
            return AnalyticsBoardUpdateSerializer
        if self.action == 'reorder':
            return AnalyticsBoardReorderSerializer
        return AnalyticsBoardSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                serializer.save(user=request.user, order=self._next_order())
        except IntegrityError:
            return Response(
                {'name': 'A board with this name already exists.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            AnalyticsBoardSerializer(serializer.instance).data,
            status=status.HTTP_201_CREATED
        )

    def _next_order(self):
        last = self.get_queryset().aggregate(last=Max('order'))['last']
        return 0 if last is None else last + 1

    def update(self, request, *args, **kwargs):
        return self._save_board(request, *args, **kwargs)

    def _save_board(self, request, *args, **kwargs):
        board = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        widget_ids = [str(wid) for wid in data['widget_ids']]
        widgets = {str(w.id): w for w in board.widgets.all()}
        unknown = set(widget_ids) - set(widgets.keys())
        if unknown:
            return Response(
                {'widget_ids': f'Unknown widget ids for this board: {sorted(unknown)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        board.name = data['name']
        try:
            with transaction.atomic():  # savepoint, so the IntegrityError doesn't break the request transaction
                board.save(update_fields=['name'])
        except IntegrityError:
            return Response(
                {'name': 'A board with this name already exists.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # widgets left out of widget_ids are removed, the rest reordered.
        board.widgets.exclude(pk__in=widget_ids).delete()
        for index, widget_id in enumerate(widget_ids):
            widget = widgets[widget_id]
            if widget.order != index:
                widget.order = index
                widget.save(update_fields=['order'])

        board = self.get_queryset().get(pk=board.pk)
        return Response(AnalyticsBoardSerializer(board).data)

    @action(detail=True, methods=['get'], url_path='values')
    def values(self, request, pk=None):
        query = TimezoneQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        tz = ZoneInfo(query.validated_data['tz'])

        board = self.get_object()
        return Response([
            get_widget_values(widget, request.user, tz)
            for widget in board.widgets.all()
        ])

    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        board_ids = [str(bid) for bid in serializer.validated_data['board_ids']]

        boards = {str(b.id): b for b in self.get_queryset()}

        # check if request contains exactly all boards
        if len(board_ids) != len(boards) or set(board_ids) != set(boards.keys()):
            return Response(
                {'detail': 'board_ids must match exactly your current boards.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ordered_boards = [boards[bid] for bid in board_ids]
        for index, board in enumerate(ordered_boards):
            board.order = index
        AnalyticsBoard.objects.bulk_update(ordered_boards, ['order'])
        return Response(AnalyticsBoardSerializer(ordered_boards, many=True).data)


class AnalyticsWidgetViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'delete', 'head', 'options']  # no PATCH: full replace via PUT

    def get_queryset(self):
        return (
            AnalyticsWidget.objects
            .filter(board__user=self.request.user)
            .prefetch_related(WIDGET_SIGNALS_PREFETCH)
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return AnalyticsWidgetCreateSerializer
        if self.action == 'update':
            return AnalyticsWidgetWriteSerializer
        return AnalyticsWidgetSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        board = serializer.validated_data['board']
        widget = serializer.save(order=board.widgets.count())
        widget = self.get_queryset().get(pk=widget.pk)
        return Response(AnalyticsWidgetSerializer(widget).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object(), data=request.data)
        serializer.is_valid(raise_exception=True)
        widget = self.get_queryset().get(pk=serializer.save().pk)  # fresh: the signals changed
        return Response(AnalyticsWidgetSerializer(widget).data)
